"""Owner coding of the refused EU non-news names (paper claim W16): the name list,
the saved pages, the coding pack and the rules the final record must meet. Rubric: eu-owner-rubric.md.

  eu_owners.py names <work> <wikidata-columns.csv>   writes eu-owner-names.csv and eu-owner-sheet.csv;
                                                     <work> as for eu_prep.py
  eu_owners.py fetch <pages> [--only a.de,b.fr]      saves each site's own pages (resumable; a later run asks
                                                     again for a name whose every request failed)
  eu_owners.py wikidata <pages> [--companies f.csv]  saves the Wikidata items (resumable); f.csv lists
                                                     companies the saved pages name (name, company)
  eu_owners.py manifest <pages>                      writes eu-owner-pages.csv
  eu_owners.py pack <pages> <pack> [--only a.de]     plain-text extracts, rubric and blank sheet
  eu_owners.py check                                 checks eu-owner-record.csv once it exists

Pages stay out of git: only the manifest is committed. Requests go through curl, one at a time, with
the User-Agent, pacing, timeout and retries of config/domaininfo.dcf. Only the site's own domain and
www.wikidata.org are asked: a redirect to another domain is recorded and not followed. robots.txt is
obeyed, as the page the User-Agent points to says."""
import collections, csv, datetime, hashlib, html, html.parser, json, os, random, re, shutil, subprocess, sys, time
import urllib.parse, urllib.robotparser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NAMES, SHEET, MANIFEST, RECORD, RUBRIC, EU_OUT = (
    os.path.join(HERE, f) for f in ("eu-owner-names.csv", "eu-owner-sheet.csv", "eu-owner-pages.csv",
                                    "eu-owner-record.csv", "eu-owner-rubric.md", "eu_prep.out"))
NAME_COLS = ["name", "state", "wd_match", "wd_qids"]
SHEET_COLS = ["name", "mark", "owner", "source", "access_date", "passage", "reason"]
MANIFEST_COLS = ["name", "url", "access_date", "sha256", "http_status"]
CODERS = ["mark_claude", "mark_codex", "mark_gemini"]
RECORD_COLS = ["name", "state", *CODERS, "final_mark", "settled_by", "owner", "source", "access_date",
               "passage", "reason"]
MARKS = ("tied", "no tie found", "unresolved")
MAX_ITEMS = 20  # a site matched only by deeper pages of more items than this gets no item


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(rows)


def write_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "wb") as f:
        f.write(data)
    os.replace(path + ".tmp", path)


# ---------------------------------------------------------------- names

def refused_eu_non_news(work):
    """The names eu_prep.py counts as refused under assignment A: (name, state)."""
    with open(os.path.join(work, "probe", "news_sets.json"), encoding="utf-8") as f:
        ns = json.load(f)
    news = set(ns["wdnews"]) | set(ns["cnews"])
    eu = {c["code"] for c in read_csv(os.path.join(work, "countries.csv"))
          if c["assignment"] == "A" and c["eu"] == "1"}
    return sorted(((r["name"], r["A"]) for r in read_csv(os.path.join(work, "pername.csv"))
                   if r["A"] in eu and r["name"] not in news and r["can_fetch"] == "false"),
                  key=lambda t: (t[1], t[0]))


def published_counts(text):
    """(total, {state: refused}) of assignment A in eu_prep.out; small states are pooled as "other EU"."""
    total = int(re.search(r"^===== Assignment A: .*?refused (\d+),", text, re.M).group(1))
    block = text.split("[A] EU non-news by member state", 1)[1].split("top 3 states", 1)[0]
    rows = re.findall(r"^  (other EU|[a-z]{2}) +\d+ +(\d+) ", block, re.M)
    return total, {k: int(v) for k, v in rows}


def count_errors(rows, published):
    """Why the rows' names and states do not match the published counts; empty when they do."""
    total, states = published
    out = []
    names = [r["name"] for r in rows]
    if len(rows) != total:
        out.append(f"{len(rows)} rows, not {total}")
    dup = sorted(n for n, k in collections.Counter(names).items() if k > 1)
    if dup:
        out.append(f"{len(dup)} names repeated")
    got = collections.Counter(r["state"] for r in rows)
    pooled = collections.Counter()
    for s, k in got.items():
        pooled[s if s in states else "other EU"] += k
        if s not in states and k >= 3:
            out.append(f"state {s}: {k} names, but pooled in eu_prep.out as having fewer than 3")
    for s in sorted(set(pooled) | set(states)):
        if pooled[s] != states.get(s, 0):
            out.append(f"state {s}: {pooled[s]} names, not {states.get(s, 0)}")
    return out


def cmd_names(work, columns):
    csv.field_size_limit(1 << 24)
    found = {r["domain"]: r for r in read_csv(columns)}
    rows = []
    for name, state in refused_eu_non_news(work):
        w = found.get(name) or {}
        qids = [q for q in (w.get("wd_qids") or "").split(";") if q]
        kind = w.get("wd_match_kind") or ""
        rows.append(dict(name=name, state=state, wd_match=kind,
                         wd_qids=";".join(qids) if kind == "root" or len(qids) <= MAX_ITEMS else ""))
    with open(EU_OUT, encoding="utf-8") as f:
        bad = count_errors(rows, published_counts(f.read()))
    if bad:
        sys.exit("the names do not match eu_prep.out: " + "; ".join(bad))
    write_csv(NAMES, NAME_COLS, rows)
    write_csv(SHEET, SHEET_COLS, [{"name": r["name"]} for r in sorted(rows, key=lambda r: r["name"])])
    print(f"{len(rows)} names match eu_prep.out")


# ---------------------------------------------------------------- requests

def settings(path=os.path.join(ROOT, "config", "domaininfo.dcf")):
    with open(path, encoding="utf-8") as f:
        return dict(re.findall(r"^([a-z_0-9]+): (.*)$", f.read(), re.M))


class Client:
    """One curl request at a time; never follows a redirect by itself."""

    def __init__(self, tmp):
        s = settings()
        self.agent, self.timeout = s["user_agent"], s["timeout_s"]
        self.gap = float(s["interval_min_s"]), float(s["interval_max_s"])
        self.attempts, self.base = int(s["max_attempts"]), float(s["retry_base_s"])
        self.after_min, self.after_cap = float(s["retry_after_min_s"]), float(s["retry_after_cap_s"])
        self.tmp = tmp
        os.makedirs(tmp, exist_ok=True)

    def wait(self, seconds):
        time.sleep(seconds)

    def once(self, url):
        self.wait(random.uniform(*self.gap))
        body, head = os.path.join(self.tmp, "body"), os.path.join(self.tmp, "head")
        for p in (body, head):
            if os.path.exists(p):
                os.remove(p)
        p = subprocess.run(["curl", "-sS", "--globoff", "--compressed", "--proto", "=http,https",
                            "--max-time", self.timeout, "--max-filesize", "8000000", "-A", self.agent,
                            "-D", head, "-o", body, "-w", "%{http_code}\t%{content_type}\t%{redirect_url}", "--", url],
                           capture_output=True, text=True)
        code, ctype, to = (p.stdout.split("\t") + ["", "", ""])[:3]
        data = open(body, "rb").read() if os.path.exists(body) else b""
        heads = open(head, "rb").read().decode("latin-1") if os.path.exists(head) else ""
        after = re.findall(r"(?im)^retry-after: *(\d+)", heads)
        return dict(url=url, status=int(code or 0) if p.returncode == 0 else 0, type=ctype, to=to, body=data,
                    after=float(after[-1]) if after else 0.0, date=datetime.datetime.now(datetime.UTC).date().isoformat(),
                    error=p.stderr.strip()[:200] if p.returncode else "")

    def get(self, url, attempts=None):
        """Asks again after a 429, a 5xx or a transport failure; any other answer is final."""
        n = attempts or self.attempts
        for i in range(1, n + 1):
            r = self.once(url)
            if not (r["status"] in (0, 429) or r["status"] >= 500) or "resolve host" in r["error"]:
                return r
            if i == n or r["after"] > self.after_cap:
                return r
            self.wait(max(r["after"], self.after_min) if r["status"] == 429 else max(r["after"], self.base * i))


def on_domain(url, name):
    host = (urllib.parse.urlsplit(url).hostname or "").lower().rstrip(".")
    return host == name or host.endswith("." + name)


TOKENS = ("claude-domain-info-study", "news-ai-access-study")


def honors_wildcards():
    """Whether urllib.robotparser reads * in a rule's path (RFC 9309); older versions compare it literally."""
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(["User-agent: *", "Disallow: /*impressum"])
    return not rp.can_fetch(TOKENS[0], "https://a.test/de/impressum") and rp.can_fetch(TOKENS[0], "https://a.test/de/about")


class Site:
    """Requests to one domain: robots.txt first, redirects followed only inside the domain."""

    def __init__(self, client, name):
        self.client, self.name, self.robots, self.pages, self.why = client, name, {}, [], ""

    def allowed(self, url):
        u = urllib.parse.urlsplit(url)
        origin = f"{u.scheme}://{u.netloc}"
        if origin not in self.robots:
            to, r = origin + "/robots.txt", None
            for _ in range(5):
                r = self.client.get(to, attempts=1)
                if not (300 <= r["status"] < 400 and r["to"] and on_domain(r["to"], self.name)):
                    break
                to = r["to"]
            rp = urllib.robotparser.RobotFileParser()
            if r["status"] == 200:
                rp.parse(r["body"].decode("utf-8", "replace").lstrip("﻿").splitlines())
            elif r["status"] == 0 or r["status"] >= 500 or r["status"] == 429:
                rp = None  # unreachable: nothing may be asked (RFC 9309)
                self.why = r["error"] or f"HTTP status {r['status']}"
            else:
                rp.parse([])
            self.robots[origin] = rp
        rp = self.robots[origin]
        return None if rp is None else all(rp.can_fetch(t, url) for t in TOKENS)

    def page(self, url, kind, attempts=None):
        """Asks for url and returns the stored entry; a redirect off the domain ends the chain."""
        first = url
        for _ in range(6):
            ok = self.allowed(url)
            if not ok:
                note = f"robots.txt unreachable: {self.why}" if ok is None else "robots.txt disallows"
                e = dict(kind=kind, asked=first, url=url, status=0, type="", note=note, body=b"",
                         date=datetime.datetime.now(datetime.UTC).date().isoformat())
                break
            r = self.client.get(url, attempts)
            e = dict(kind=kind, asked=first, url=url, status=r["status"], type=r["type"], note=r["error"],
                     body=r["body"], date=r["date"])
            if not (300 <= r["status"] < 400 and r["to"]):
                break
            if not on_domain(r["to"], self.name):
                e["note"] = "redirects off the domain, to " + (urllib.parse.urlsplit(r["to"]).hostname or "?")
                break
            e["note"] = "too many redirects"
            url = r["to"]
        self.pages.append(e)
        return e


# ---------------------------------------------------------------- pages

class Text(html.parser.HTMLParser):
    """Visible text, links, title, meta description and JSON-LD of a page."""
    SKIP = {"script", "style", "template", "svg"}
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "footer", "header",
             "article", "td", "dt", "dd", "address", "ul", "table", "nav", "main"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.links, self.meta, self.ld = [], [], {}, []
        self.skip = self.a = self.title = None
        self.in_ld = self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.skip:
            return
        if tag in self.SKIP:
            self.skip = tag
            self.in_ld = tag == "script" and "ld+json" in (a.get("type") or "")
            if self.in_ld:
                self.ld.append("")
        elif tag == "meta":
            k = (a.get("name") or a.get("property") or "").lower()
            if k in ("description", "author", "publisher", "copyright", "og:site_name") or \
                    re.fullmatch(r"dc(terms)?\.(rights|publisher|creator)", k):
                self.meta.setdefault(k, a.get("content") or "")
        elif tag == "title" and self.title is None:
            self.title, self.in_title = "", True
        elif tag == "a":
            self.a = [a.get("href") or "", (a.get("title") or "") + " "]
            self.links.append(self.a)
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip:
                self.skip = None
            return
        if tag == "a":
            self.a = None
        if tag == "title":
            self.in_title = False
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self.skip:
            if self.in_ld:
                self.ld[-1] += data
            return
        if self.in_title:
            self.title += data
            return
        self.out.append(data)
        if self.a is not None:
            self.a[1] += data

    def text(self):
        lines = (re.sub(r"\s+", " ", x).strip() for x in "".join(self.out).split("\n"))
        kept, last = [], None
        for x in lines:
            if x and x != last:
                kept.append(x)
                last = x
        return "\n".join(kept)


def decode(body, ctype):
    m = re.search(r"charset=[\"']?([\w-]+)", ctype or "", re.I) or \
        re.search(r"<meta[^>]+charset=[\"']?([\w-]+)", body[:4096].decode("latin-1"), re.I)
    loose = body.decode("utf-8", "replace")
    bad = loose.count("\ufffd")
    damaged = sum(c > "\x7f" for c in loose) - bad > bad  # more good than bad sequences: UTF-8 with a few invalid bytes
    for enc in ([m.group(1)] if m else []) + ["utf-8"] + ([] if damaged else ["cp1252"]):
        try:
            return body.decode(enc)
        except (LookupError, UnicodeError):  # the codec "undefined" raises a plain UnicodeError
            pass
    return loose


def parse(body, ctype):
    t = Text()
    t.feed(decode(body, ctype))
    t.close()
    return t


# kind, pages kept of it, words looked for in the link's text and path
KINDS = [
    ("imprint", 2, r"impressum|imprint|mentions?[-_ ]?l[eé]gales|aviso[-_ ]?legal|not[ea][-_ ]?legal[ei]|colofon|"
                   r"impresszum|tir[aá][žz]|legal[-_ ]?notice|informa\w+[-_ ]legal|ficha[-_ ]?t[eé]cnica|редакция|"
                   r"ταυτ[όο]τητα|taytothta|taftotita|redaktionen|redakce|redakcia|redakcja|redaktion"),
    ("about", 2, r"about|[üu](e)?ber[-_ ]?uns|unternehmen|qui[-_ ]?sommes|chi[-_ ]?siamo|\bo[-_ ]n[aá]s\b|\bo[-_ ]nama\b|"
                 r"over[-_ ]?ons|qui[eé]nes[-_ ]?somos|sobre[-_ ]?n[oó]s|quem[-_ ]?somos|r[oó]lunk|despre|за[-_ ]нас|за[-_ ]нас|"
                 r"za[-_ ]nas|ποιοι|σχετικ[άα]|\bom[-_ ]oss?\b|\bom[-_ ](blocket|bonnier|euroinvestor)|par[-_ ]mums|"
                 r"corporate|azienda|grupp[oe]|groupe|o[-_ ]firmie|over[-_ ](dpg|autotrack|independer)"),
    ("terms", 1, r"terms|\bagb\b|nutzungsbedingungen|conditions[-_ ]g[ée]n|conditions[-_ ]d|\bcg[uv]\b|condizioni|regulamin|"
                 r"voorwaarden|condiciones|termos|termeni|[áa]ltal[áa]nos|[áa]szf|felhaszn[áa]l|общи[-_ ]условия|"
                 r"условия|[όο]ροι|oroi|podm[ií]nky|podmienky|villkor|vilk[åa]r|uvjeti|noteikumi"),
    ("privacy", 1, r"privacy|datenschutz|confidentialit|prywatno|privacidad|privacidade|privatnost|adatv[ée]d|adatkez|"
                   r"поверител|лични[-_ ]данни|απορρ|προσωπικ|integritet|persondata|personuppgift|ochrana|gdpr|rodo|priv[āa]tum"),
    ("contact", 1, r"kontakt|contact|contatti|kapcsolat|контакт|επικοινων"),
]
GUESSES = {"de": ["/impressum"], "at": ["/impressum"], "fr": ["/mentions-legales"], "es": ["/aviso-legal"],
           "hu": ["/impresszum"], "it": ["/note-legali"], "nl": ["/colofon"], "pl": ["/o-nas"]}


def pick_links(links, base, name):
    """([(kind, url)] to ask for, [(kind, host)] legal links that leave the domain)."""
    take, off, seen = [], [], {urllib.parse.urldefrag(base)[0]}
    for kind, quota, words in KINDS:
        rx, cand = re.compile(words, re.I), []
        for i, (href, text) in enumerate(links):
            try:
                url = urllib.parse.urldefrag(urllib.parse.urljoin(base, href.strip()))[0]
                u = urllib.parse.urlsplit(url)
                host = u.hostname
            except ValueError:
                continue
            if u.scheme not in ("http", "https") or not host:
                continue
            text = re.sub(r"\s+", " ", text).strip()
            path = urllib.parse.unquote(u.path)
            in_text = len(text) <= 60 and bool(rx.search(text))
            in_path = len(path) <= 60 and bool(rx.search(path))
            if not (in_text or in_path):
                continue
            if not on_domain(url, name):
                if in_text and kind != "contact" and (kind, host) not in off:
                    off.append((kind, host))
                continue
            cand.append((-(in_text + in_path), len(text), i, url))
        n = 0
        for *_, url in sorted(cand):
            if n < quota and url not in seen:
                seen.add(url)
                take.append((kind, url.replace(" ", "%20")))
                n += 1
    return take, off


def is_page(e):
    return e["status"] == 200 and len(e["body"]) > 0 and ("html" in e["type"] or not e["type"] or "text/" in e["type"])


def answered(e):
    """Whether the site answered: a block, a redirect or a robots rule is an answer, a 429 or a 5xx is not."""
    return 0 < e["status"] < 500 and e["status"] != 429 or "disallows" in e["note"]


def fetch_site(client, name, state):
    """All requests for one name; returns (pages, legal links off the domain)."""
    s = Site(client, name)
    home = None
    for round_ in range(client.attempts):
        if round_:
            client.wait(client.base * round_)
            s.robots = {k: v for k, v in s.robots.items() if v is not None}
        tried = []
        for url in (f"https://www.{name}/", f"https://{name}/", f"http://{name}/"):
            e = s.page(url, "home", attempts=1)
            tried.append(e)
            if is_page(e):
                home = e
                break
        # Ask again only when nothing answered.
        if home or any(map(answered, tried)) or all("resolve host" in e["note"] for e in tried):
            break
    take, off = [], []
    if home:
        take, off = pick_links(parse(home["body"], home["type"]).links, home["url"], name)
    left = any("off the domain" in e["note"] for e in s.pages)
    if (home and not any(k in ("imprint", "about", "terms") for k, _ in take)) or (not home and left):
        base = home["url"] if home else f"https://www.{name}/"
        take += [("guess", urllib.parse.urljoin(base, p)) for p in GUESSES.get(state, []) + ["/about"]]
    for kind, url in take:
        s.page(url, kind)
    return s.pages, off


def save_site(pages_dir, name, entries, off):
    d = os.path.join(pages_dir, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    out = []
    for i, e in enumerate(entries):
        e = dict(e)
        body = e.pop("body")
        e["file"] = e["sha256"] = ""
        if body:
            e["file"], e["sha256"] = f"{i:02d}-{e['kind']}.body", hashlib.sha256(body).hexdigest()
            write_atomic(os.path.join(d, e["file"]), body)
        out.append(e)
    meta = dict(name=name, pages=out, off_domain_links=off)
    write_atomic(os.path.join(d, "meta.json"), json.dumps(meta, ensure_ascii=False, indent=1).encode())


def load_meta(pages_dir, name):
    p = os.path.join(pages_dir, name, "meta.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def cmd_fetch(pages_dir, only=None):
    if not honors_wildcards():
        sys.exit("fetch stopped: this Python's urllib.robotparser does not honor wildcards in robots.txt "
                 "(Disallow: /*impressum); use a newer Python")
    rows = [r for r in read_csv(NAMES) if not only or r["name"] in only]
    client = Client(os.path.join(pages_dir, "_tmp"))
    silent = []
    for i, r in enumerate(rows, 1):
        saved = load_meta(pages_dir, r["name"])
        if saved and any(map(answered, saved["pages"])):
            continue
        if saved:
            print(f"{r['name']}: no request was answered before, asking again", flush=True)
        entries, off = fetch_site(client, r["name"], r["state"])
        save_site(pages_dir, r["name"], entries, off)
        print(f"{i}/{len(rows)} {r['name']}: " + " ".join(f"{e['kind']}={e['status']}" for e in entries), flush=True)
        if not any(map(answered, entries)):
            silent.append(r["name"])
    if silent:
        print(f"no answer from {len(silent)} names: {', '.join(silent)}; the next run asks them again", flush=True)
    print("fetch complete", flush=True)


# ---------------------------------------------------------------- Wikidata

WD = "https://www.wikidata.org/"
HOP = ["P127", "P749", "P137", "P123", "P361", "P449"]  # claims that name a company: the one hop
SHOWN = [("P31", "instance of"), ("P452", "industry"), ("P856", "official website"), ("P127", "owned by"),
         ("P749", "parent organization"), ("P137", "operator"), ("P123", "publisher"), ("P361", "part of"),
         ("P449", "original broadcaster"), ("P1056", "product"), ("P355", "has subsidiary"), ("P1830", "owner of")]
QID = re.compile(r"Q[1-9][0-9]*")


def item_url(q):
    return f"{WD}wiki/Special:EntityData/{q}.json"


def item_of(source):
    """The QID a source names, as an id or as a Wikidata address; None for anything else."""
    m = re.fullmatch(r"(?:https?://(?:www\.)?wikidata\.org/(?:wiki/|entity/|wiki/Special:EntityData/))?(Q[1-9][0-9]*)(?:\.json)?",
                     source)
    return m and m.group(1)


def claim_values(entity, prop):
    """[(value, end year or "")], deprecated statements left out; a value is a QID or a string."""
    out = []
    for c in (entity.get("claims") or {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if c.get("rank") == "deprecated" or v is None:
            continue
        ends = [q["datavalue"]["value"]["time"][1:5] for q in c.get("qualifiers", {}).get("P582", []) if "datavalue" in q]
        ended = ends[0] if ends else ("?" if "P582" in c.get("qualifiers", {}) else "")
        out.append((v.get("id") if isinstance(v, dict) else v, ended))
    return out


class Wikidata:
    def __init__(self, pages_dir, client=None):
        self.dir, self.client = os.path.join(pages_dir, "_wikidata"), client
        self.index = os.path.join(self.dir, "index.json")
        self.meta = {"pages": {}, "labels": {}, "searches": {}}
        if os.path.exists(self.index):
            with open(self.index, encoding="utf-8") as f:
                self.meta = json.load(f)

    def save(self):
        write_atomic(self.index, json.dumps(self.meta, ensure_ascii=False, indent=1).encode())

    def ask(self, key, url):
        """The JSON answer, from disk when it is there."""
        path, m = os.path.join(self.dir, key + ".json"), self.meta["pages"].get(key)
        if not (m and m["status"] == 200 and os.path.exists(path)):
            if self.client is None:
                return None
            r = self.client.get(url)
            for _ in range(3):
                if 300 <= r["status"] < 400 and r["to"].startswith(WD):
                    r = self.client.get(r["to"])
            if r["status"] == 200:
                write_atomic(path, r["body"])
            self.meta["pages"][key] = dict(url=url, status=r["status"], date=r["date"],
                                           sha256=hashlib.sha256(r["body"]).hexdigest() if r["body"] else "")
            self.save()
            if r["status"] != 200:
                return None
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def item(self, q):
        d = self.ask(q, item_url(q))
        return next(iter(d["entities"].values())) if d and d.get("entities") else None

    def search(self, company, lang):
        key = "search-" + hashlib.sha256(f"{company}|{lang}".encode()).hexdigest()[:16]
        q = urllib.parse.urlencode(dict(action="wbsearchentities", search=company, language=lang, uselang="en",
                                        type="item", limit=3, format="json"))
        d = self.ask(key, f"{WD}w/api.php?{q}")
        return [x["id"] for x in (d or {}).get("search", [])]

    def add_labels(self, qids):
        todo = sorted({q for q in qids if q not in self.meta["labels"]})
        for i in range(0, len(todo), 50):
            part = todo[i:i + 50]
            key = "labels-" + hashlib.sha256("|".join(part).encode()).hexdigest()[:16]
            q = urllib.parse.urlencode(dict(action="wbgetentities", ids="|".join(part), props="labels|descriptions",
                                            format="json"))
            d = self.ask(key, f"{WD}w/api.php?{q}")
            for k, e in ((d or {}).get("entities") or {}).items():
                self.meta["labels"][k] = label(e)
        self.save()


def label(entity):
    ls = entity.get("labels") or {}
    for k in ("en", "mul", "de", "fr", "pl", "nl", "es", "it"):
        if k in ls:
            return ls[k]["value"]
    return next(iter(ls.values()))["value"] if ls else entity.get("id", "?")


def lang_of(state):
    return {"at": "de", "be": "nl", "cz": "cs", "dk": "da", "gr": "el", "ie": "en", "se": "sv"}.get(state, state)


def company_key(name, company):
    return f"{name}|{company}"


def cmd_wikidata(pages_dir, companies=None):
    wd = Wikidata(pages_dir, Client(os.path.join(pages_dir, "_tmp")))
    states = {r["name"]: r["state"] for r in read_csv(NAMES)}
    qids = {q for r in read_csv(NAMES) for q in r["wd_qids"].split(";") if q}
    shown, hop = set(), set()
    for q in sorted(qids):
        e = wd.item(q)
        if e:
            hop |= {v for p in HOP for v, _ in claim_values(e, p) if v}
    for r in read_csv(companies) if companies else []:
        found = []
        for lang in dict.fromkeys((lang_of(states[r["name"]]), "en")):
            found += [q for q in wd.search(r["company"], lang) if q not in found]
        wd.meta["searches"][company_key(r["name"], r["company"])] = found[:3]
        hop |= set(found[:3])
    for q in sorted(hop - qids):
        wd.item(q)
    for q in sorted(qids | hop):
        e = wd.item(q)
        if e:
            shown |= {v for p, _ in SHOWN for v, _ in claim_values(e, p)[:15] if v and QID.fullmatch(str(v))}
    wd.add_labels(shown)
    bad = [k for k, m in wd.meta["pages"].items() if m["status"] != 200]
    print(f"{len(qids)} items of the domains, {len(hop - qids)} one hop away; {len(bad)} requests failed {bad[:10]}")


def items_of(wd, row):
    """[(qid, why)] a name may rest on: its own items, then one hop from them or from its pages."""
    out = {q: "item whose official website is " +
           ("this site" if row["wd_match"] == "root" else "a deeper page or a subdomain of this site")
           for q in row["wd_qids"].split(";") if q}
    for q in list(out):
        for p, words in SHOWN:
            if p in HOP:
                for v, _ in claim_values(wd.item(q) or {}, p):
                    if v:
                        out.setdefault(v, f"one hop: named by {q} ({words})")
    for k, found in wd.meta["searches"].items():
        name, company = k.split("|", 1)
        if name == row["name"]:
            for q in found:
                out.setdefault(q, f'one hop: Wikidata search result for "{company}", a company the pages name; '
                                  "use it only if it is the same company")
    return list(out.items())


def show_item(wd, q, why):
    e = wd.item(q)
    if not e:
        return f"--- Wikidata {q} ({why}): not retrieved\n"
    desc = (e.get("descriptions") or {}).get("en", {}).get("value", "")
    lines = [f"--- Wikidata {q}, access date {wd.meta['pages'][q]['date']}", f"({why})",
             f"label: {label(e)}", f"description: {desc}"]
    for p, words in SHOWN:
        vs = claim_values(e, p)
        if vs:
            lines.append(f"{words}: " + "; ".join(
                (f"{wd.meta['labels'].get(v, v)} ({v})" if QID.fullmatch(str(v)) else str(v)) + (f" [ended {x}]" if x else "")
                for v, x in vs[:15]) + (f"; and {len(vs) - 15} more" if len(vs) > 15 else ""))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- manifest and coding pack

def cmd_manifest(pages_dir):
    wd, out = Wikidata(pages_dir), []
    for r in read_csv(NAMES):
        m = load_meta(pages_dir, r["name"])
        if not m:
            sys.exit(f"{r['name']} is not fetched yet")
        out += [dict(name=r["name"], url=e["url"], access_date=e["date"], sha256=e["sha256"],
                     http_status=e["status"] or "none") for e in m["pages"]]
        for q, _ in items_of(wd, r):
            p = wd.meta["pages"].get(q)
            if p:
                out.append(dict(name=r["name"], url=p["url"], access_date=p["date"], sha256=p["sha256"],
                                http_status=p["status"] or "none"))
    out += [dict(name="(Wikidata lookups)", url=p["url"], access_date=p["date"], sha256=p["sha256"],
                 http_status=p["status"] or "none")
            for k, p in sorted(wd.meta["pages"].items()) if not QID.fullmatch(k)]
    write_csv(MANIFEST, MANIFEST_COLS, out)
    print(f"{len(out)} rows")


OWNER_WORDS = re.compile(
    r"\b(GmbH|AG|KG|SE|S\.?A\.?S?|SARL|S\.?A\.?R\.?L|S\.?p\.?A|S\.?r\.?l|S\.?L\.?U?|B\.?V|N\.?V|Kft|Zrt|Nyrt|a\.\s?s|s\.\s?r\.\s?o|"
    r"sp\. z o\. ?o|A/S|ApS|AB|d\.\s?o\.\s?o|SIA|Ltd|Limited|Inc)\b|ЕООД|ООД|\bАД\b|Α\.?Ε\b|"
    r"publisher|herausgeber|verlag|[ée]diteur|[ée]dit[ée] par|editore|uitgever|wydawc|kiad[óo]|vydavate|издател|εκδ[όο]τ|"
    r"group|gruppe|groupe|gruppo|grupo|grupa|groep|konzern|koncern|holding|subsidiary|tochter|filiale|"
    r"dochter|sp[óo][łl]k|copyright|©|responsable|administrator|verantwortlich|titolare|beheerder|media", re.I)


# phrases that state a tie to a named company; excerpt keeps them before it spends its length on OWNER_WORDS
TIE_WORDS = re.compile(
    r"Mediengruppe|Media ?Group|(?i:geh[öo]rt zu[rm]?|teil der|marke der|unternehmen der|tochter der|part of|belongs to|"
    r"subsidiary of|owned by|fait partie d\w+|appartient (?:au|à)|filiale (?:média )?d\w+|site du groupe|onderdeel van|"
    r"maakt deel uit van|uitgave van|częścią|nale[żz]\w+ do|właścicielem|pertene\w+ al?|parte del|parte din|"
    r"част от|собственост на|tulajdonosa|en del av|ingår i|ejes af|součástí|súčasťou|dio)"
    r"(?:\s\w+){0,3}\s(?=[\"„“«]?[A-ZÀ-ÖØ-ÞŁŚŻŠČА-Я])")


def redact(text):
    text = re.sub(r"[\w.+-]+\s?(?:@|\(at\)|\[at\])\s?[\w-]+(?:\.[\w-]+)+", "[email]", text)
    return re.sub(r"(?<![\w/])(?:\+|00)\d[\d\s()./-]{7,18}\d", "[phone]", text)


def excerpt(text, head=1500, tail=0, windows=2500, reach=160, ties=1600):
    """The start, the end and the passages around stated ties and owner words; gaps are marked."""
    n = len(text)
    spans = [(0, min(head, n))] + ([(max(0, n - tail), n)] if tail else [])
    for words, limit in ((TIE_WORDS, ties), (OWNER_WORDS, windows)):
        used = 0
        for m in words.finditer(text):
            a, b = max(0, m.start() - reach), min(n, m.end() + reach)
            if any(x <= m.start() and m.end() <= y for x, y in spans):
                continue
            if used + b - a > limit:
                break
            used += b - a
            spans.append((a, b))
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    return "\n[...]\n".join(text[a:b].strip() for a, b in merged) + ("\n[...]" if merged[-1][1] < n else "")


def ld_owners(blocks):
    """Organization names a page's JSON-LD gives as publisher, parent or legal name."""
    out = []

    def walk(x):
        if isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            for k, v in x.items():
                if k in ("publisher", "parentOrganization", "copyrightHolder", "legalName", "sourceOrganization",
                         "ownershipFundingInfo"):
                    for y in v if isinstance(v, list) else [v]:
                        n = y.get("name") if isinstance(y, dict) else y
                        if isinstance(n, str) and f"{k}: {n}" not in out:
                            out.append(f"{k}: {n}")
                walk(v)
    for b in blocks:
        try:
            walk(json.loads(b, strict=False))
        except ValueError:
            pass
    return out[:10]


def pdf_text(path):
    """The text of a saved PDF, through pdftotext (poppler); pack stops without it rather than drop the page."""
    if not shutil.which("pdftotext"):
        sys.exit("pack needs pdftotext (poppler) to read the saved PDF pages")
    p = subprocess.run(["pdftotext", "-enc", "UTF-8", path, "-"], capture_output=True)
    if p.returncode:
        sys.exit(f"pdftotext failed on {path}")
    return p.stdout.decode("utf-8", "replace")


def extract(pages_dir, wd, row):
    m = load_meta(pages_dir, row["name"])
    out, seen, menu = [f"=== {row['name']}\n"], set(), set()
    last = {(e["asked"], e["kind"]): i for i, e in enumerate(m["pages"])}
    for i, e in enumerate(m["pages"]):
        if last[(e["asked"], e["kind"])] != i:
            continue  # asked again later: only the last answer is shown
        head = f"--- Page ({e['kind']}): {e['url']}\naccess date {e['date']}, HTTP status {e['status'] or 'none'}"
        if e["note"]:
            head += f", {e['note']}"
        if not e["file"] or e["status"] != 200:
            out.append(head + "\n")
            continue
        if e["sha256"] in seen:
            out.append(head + "\n(same content as a page above)\n")
            continue
        seen.add(e["sha256"])
        with open(os.path.join(pages_dir, row["name"], e["file"]), "rb") as f:
            body = f.read()
        if "application/pdf" in e["type"]:
            text = pdf_text(os.path.join(pages_dir, row["name"], e["file"])).strip()
            out.append(redact(f"{head}\n(PDF)\n" + (excerpt(text) if text else "(no readable text)")) + "\n")
            continue
        if "html" not in e["type"] and "text/" not in e["type"] and e["type"]:
            out.append(head + f"\n(not a text page: {e['type']})\n")
            continue
        t = parse(body, e["type"])
        lines = [head, f"title: {re.sub(r'\s+', ' ', t.title or '').strip()}"]
        lines += [f"meta {k}: {html.unescape(v)[:300]}" for k, v in t.meta.items() if v]
        lines += [f"structured data, {x}" for x in ld_owners(t.ld)]
        text = t.text()
        if e["kind"] == "home":
            menu = set(text.split("\n"))
        else:  # menus and footers repeat the home page
            text = "\n".join(x for x in text.split("\n") if x not in menu)
        if not text.strip():
            lines.append("(no readable text besides what the home page shows)" if menu else "(no readable text)")
        elif e["kind"] == "home":
            lines.append(excerpt(text, head=400, tail=1200, windows=800))
        else:
            lines.append(excerpt(text))
        out.append(redact("\n".join(lines)) + "\n")
    if m["off_domain_links"]:
        out.append("--- Legal links on the home page that leave the domain (not followed, not a source)\n" +
                   "\n".join(f"{k}: {h}" for k, h in m["off_domain_links"]) + "\n")
    items = items_of(wd, row)
    out += [show_item(wd, q, why) for q, why in items]
    if not items:
        out.append("--- Wikidata: no item found for this site\n")
    return "\n".join(out)


def cmd_pack(pages_dir, pack, only=None):
    wd = Wikidata(pages_dir)
    # the batch comes from the full list, so that --only replaces an extract where it stands
    rows = [(i // 25 + 1, r) for i, r in enumerate(sorted(read_csv(NAMES), key=lambda r: r["name"]))
            if not only or r["name"] in only]
    missing = [r["name"] for _, r in rows if not load_meta(pages_dir, r["name"])]
    if missing:
        sys.exit(f"{len(missing)} names are not fetched yet")
    sizes, batches = [], collections.Counter()
    for batch, r in rows:
        data = extract(pages_dir, wd, r).encode()
        sizes.append(len(data))
        batches[batch] += len(data)
        write_atomic(os.path.join(pack, "extracts", f"batch-{batch}", r["name"] + ".txt"), data)
    shutil.copy(RUBRIC, os.path.join(pack, "rubric.md"))
    shutil.copy(SHEET, os.path.join(pack, "blank-sheet.csv"))
    print(f"{len(rows)} extracts, {sum(sizes)} bytes, largest {max(sizes)}; bytes per batch: {dict(batches)}")


# ---------------------------------------------------------------- the final record

PASSAGE_MAX = 200
# phone numbers redact leaves alone: after a word such as Tel., or a national number with a leading 0 and a separator
# (Hungarian company numbers, 01-09-123456, have that shape too and are let through)
PHONE = re.compile(
    r"\b(?:tel|tél|telefon|telefono|teléfono|telefone|telefoon|téléphone|telephone|phone|fax|telefax|τηλ|τηλέφωνο|тел|телефон)"
    r"\b[\s.:]*[+(]?\d[\d\s()./-]{4,}\d|"
    r"(?<![\w/.-])\(?0(?!\d-\d\d-\d{6}\b)(?=\d{0,5}[\s()./-]+\d)(?:[\s()./-]*\d){8,12}(?!\d)", re.I)


def has_contact(text):
    return redact(text) != text or bool(PHONE.search(text))


def record_errors(rows, names, published, saved):
    """Why the record breaks the rules; empty when it holds. names: rows of eu-owner-names.csv;
    saved: rows of eu-owner-pages.csv."""
    out = count_errors(rows, published)
    if {(r["name"], r["state"]) for r in rows} != {(r["name"], r["state"]) for r in names}:
        out.append("the names or states differ from eu-owner-names.csv")
    pages = {(p["name"], p["url"], p["access_date"]) for p in saved if p["http_status"] == "200"}
    for r in rows:
        n = r["name"]
        for c in CODERS + ["final_mark"]:
            if r[c] not in MARKS:
                out.append(f"{n}: {c} is {r[c]!r}")
        marks = {r[c] for c in CODERS}
        if len(marks) == 1:
            if r["final_mark"] not in marks or r["settled_by"] != "agreement":
                out.append(f"{n}: three-way agreement is final")
        elif r["settled_by"] != "maintainer":
            out.append(f"{n}: no three-way agreement, so the maintainer settles it")
        if r["final_mark"] == "tied":
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["access_date"]):
                out.append(f"{n}: tied without an access date")
            for c, words in (("source", "a source"), ("owner", "an owner"), ("passage", "a passage")):
                if not r[c].strip():
                    out.append(f"{n}: tied without {words}")
        for s in r["source"].split():
            q = item_of(s)
            if not (q or on_domain(s, n)):
                out.append(f"{n}: source {s} is neither on the domain nor a Wikidata item")
            elif r["final_mark"] == "tied" and (n, item_url(q) if q else s, r["access_date"]) not in pages:
                out.append(f"{n}: source {s} of that date is not a saved page of this name")
        if len(r["passage"]) > PASSAGE_MAX:
            out.append(f"{n}: passage of {len(r['passage'])} characters, over {PASSAGE_MAX}")
        if has_contact(r["passage"]):
            out.append(f"{n}: passage with an e-mail address or a phone number")
        if r["final_mark"] == "unresolved":
            if not r["reason"].strip():
                out.append(f"{n}: unresolved without a reason")
            elif not re.match(r"(page unreachable|ambiguous)\b", r["reason"]):
                out.append(f"{n}: the reason starts with neither 'page unreachable' nor 'ambiguous'")
    return out


def cmd_check():
    with open(EU_OUT, encoding="utf-8") as f:
        bad = record_errors(read_csv(RECORD), read_csv(NAMES), published_counts(f.read()), read_csv(MANIFEST))
    if bad:
        sys.exit("\n".join(bad))
    print("the record holds:", dict(collections.Counter(r["final_mark"] for r in read_csv(RECORD))))


def main(argv):
    cmd, args = (argv[0] if argv else ""), argv[1:]
    opt = None
    for flag in ("--only", "--companies"):
        if flag in args:
            i = args.index(flag)
            opt = args[i + 1]
            del args[i:i + 2]
    if cmd == "names" and len(args) == 2:
        cmd_names(*args)
    elif cmd == "fetch" and len(args) == 1:
        cmd_fetch(args[0], set(opt.split(",")) if opt else None)
    elif cmd == "wikidata" and len(args) == 1:
        cmd_wikidata(args[0], opt)
    elif cmd == "manifest" and len(args) == 1:
        cmd_manifest(args[0])
    elif cmd == "pack" and len(args) == 2:
        cmd_pack(*args, set(opt.split(",")) if opt else None)
    elif cmd == "check" and not args:
        cmd_check()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
