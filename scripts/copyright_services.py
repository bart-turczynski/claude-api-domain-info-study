"""Copyright-sensitive services joined to the stored Tranco 100k domain_info answers.

The write-up is study/copyright-services.md. No domain_info call and no
visit to any listed service: the frame comes from stored source documents only, and the
endpoint evidence is the stored run domaininfo-tranco-PY2NJ (2026-11-12/13).

Usage (stdlib only, run with python3 -I):
  python3 -I scripts/copyright_services.py wikidata-fetch --raw-dir data/raw/ustr-notorious-YYYYMMDD [--endpoint wdqs|qlever]
      NETWORK, one SPARQL query (retried on HTTP 429/5xx). Stores the lyrics and book
      frame (items of the WD_CLASSES classes, P31/P279*, with P856) as
      wikidata-frame.json, the query as wikidata-frame.rq, and its record in fetch.json.
  python3 -I scripts/copyright_services.py manifest --raw-dir data/raw/ustr-notorious-YYYYMMDD [--out ...]
      -> data/raw/ustr-notorious-YYYYMMDD.sha256 (sha256sum format)
  python3 -I scripts/copyright_services.py frame --raw-dir data/raw/ustr-notorious-YYYYMMDD [--psl-dir ...] [--out ...]
      Offline. Reads the stored pdftotext output of each USTR Notorious Markets review
      (<vintage>-review-notorious-markets.txt) and the stored Wikidata answer
      (wikidata-frame.json), and writes the manifest (default
      study/copyright-services-manifest.csv): one row per (source, vintage, entry,
      listed domain), with provenance and the registrable root. No endpoint answer.
  python3 -I scripts/copyright_services.py join [--manifest ...] [--names ...] [--sample ...] [--out-joined ...] [--out-counts ...]
      Offline. Joins the manifest's roots to data/derived/domaininfo-names.csv. Names in
      a --sample file (study/reference/sample.csv for the blind runs) are dropped before
      any count and only their number is written; the default, since the final numbers
      pass, drops none. Writes the per-root file (default
      study/copyright-services-joined.csv) and the counts with Wilson 95% intervals
      (default study/copyright-services-counts.csv).

A root outside the Tranco 100k is "not_in_100k" (never asked, never allowed). A stored
answer other than a clean true/false (an error, a non-200 status) is "failed", never
allowed. Being named in a USTR review is an allegation reported by right holders, not an
adjudicated violation: the review itself says it "does not make findings of legal
violations".
"""
import argparse, collections, csv, json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I leaves it off
import external_sources as es  # noqa: E402
import owner_families as of  # noqa: E402

ROOT = es.ROOT
RAW_PREFIX = "ustr-notorious-"
NAMES = os.path.join(ROOT, "data/derived/domaininfo-names.csv")
SAMPLE = ""  # the full 100k; pass study/reference/sample.csv for the blind runs
MANIFEST = os.path.join(ROOT, "study/copyright-services-manifest.csv")
JOINED = os.path.join(ROOT, "study/copyright-services-joined.csv")
COUNTS = os.path.join(ROOT, "study/copyright-services-counts.csv")
RUN_ID = "domaininfo-tranco-PY2NJ"

# USTR reviews: vintage -> (stored text, source URL, release date per the press release)
VINTAGES = {
    "2025": ("2025-review-notorious-markets.txt",
             "https://ustr.gov/sites/default/files/files/Press/Releases/2026/2025%20Notorious%20Markets%20List%20(final).pdf",
             "2026-03-03"),
    "2024": ("2024-review-notorious-markets.txt",
             "https://ustr.gov/sites/default/files/2024%20Review%20of%20Notorious%20Markets%20of%20Counterfeiting%20and%20Piracy%20(final).pdf",
             "2025-01"),
    "2023": ("2023-review-notorious-markets.txt",
             "https://ustr.gov/sites/default/files/2023_Review_of_Notorious_Markets_for_Counterfeiting_and_Piracy_Notorious_Markets_List_final.pdf",
             "2024-01"),
    "2022": ("2022-review-notorious-markets.txt",
             "https://ustr.gov/sites/default/files/2023-01/2022%20Notorious%20Markets%20List%20(final).pdf",
             "2023-01-31"),
    "2021": ("2021-review-notorious-markets.txt",
             "https://ustr.gov/sites/default/files/IssueAreas/IP/2021%20Notorious%20Markets%20List.pdf",
             "2022-02-17"),
}
WIKIDATA_FILE = "wikidata-frame.json"
WIKIDATA_QUERY_FILE = "wikidata-frame.rq"
ENDPOINTS = {"wdqs": "https://query.wikidata.org/sparql", "qlever": "https://qlever.dev/api/wikidata"}
FETCH_FILE = "fetch.json"

# USTR online entry -> (section, service type). Section: "online" for a service that
# offers content or goods to users, "infrastructure" for hosting and
# piracy-as-a-service providers that serve other sites. Our reading of each entry's text.
ENTRY_TYPES = {
    "1337X": ("online", "torrent_index"),
    "1FICHIER": ("online", "cyberlocker"),
    "2EMBED": ("infrastructure", "piracy_as_a_service"),
    "ALIEXPRESS": ("online", "marketplace"),
    "AMARUTU": ("infrastructure", "hosting"),
    "BLUEANGELHOST": ("infrastructure", "hosting"),
    "CHALOOS": ("online", "iptv"),
    "CHOMIKUJ": ("online", "cyberlocker"),
    "DYTT8": ("online", "torrent_index"),
    "EGY.BEST": ("online", "streaming_linking"),
    "FLVTO": ("online", "stream_ripping"),
    "FMOVIES / BMOVIES / BFLIX": ("online", "streaming_linking"),
    "GLOBE IPTV": ("infrastructure", "piracy_as_a_service"),
    "ISTAR": ("online", "iptv"),
    "LALASTREAMS": ("online", "streaming_linking"),
    "MP3JUICES": ("online", "stream_ripping"),
    "MPGH": ("online", "game_piracy"),
    "NEWALBUMRELEASES": ("online", "download_linking"),
    "PHIMMOI": ("online", "streaming_linking"),
    "POPCORN TIME": ("online", "streaming_linking"),
    "RARBG": ("online", "torrent_index"),
    "REVENUEHITS": ("infrastructure", "ad_network"),
    "TOKOPEDIA": ("online", "marketplace"),
    "UPLOADED": ("online", "cyberlocker"),
    "ANIWATCH": ("online", "streaming_linking"),
    "AVITO": ("online", "marketplace"),
    "BAIDU WANGPAN": ("online", "cloud_storage"),
    "BESTBUYIPTV": ("online", "iptv"),
    "BUKALAPAK": ("online", "marketplace"),
    "CUEVANA": ("online", "streaming_linking"),
    "CUEVANA3": ("online", "streaming_linking"),
    "DDOS-GUARD": ("infrastructure", "hosting"),
    "DHGATE": ("online", "marketplace"),
    "DOUYIN SHANGCHENG (DOUYIN MALL)": ("online", "marketplace"),
    "FIRE VIDEO PLAYER": ("infrastructure", "piracy_as_a_service"),
    "FITGIRL-REPACKS": ("online", "game_piracy"),
    "FLOKINET": ("infrastructure", "hosting"),
    "FMOVIES": ("online", "streaming_linking"),
    "GENIPTV": ("online", "iptv"),
    "HIANIME": ("online", "streaming_linking"),
    "INDIAMART": ("online", "marketplace"),
    "KRAKENFILES": ("online", "cyberlocker"),
    "LIBGEN": ("online", "shadow_library"),
    "MAGISTV": ("online", "iptv"),
    "MEGACLOUD": ("infrastructure", "piracy_as_a_service"),
    "MIG FLASH": ("online", "game_piracy"),
    "MYFLIXERZ": ("online", "streaming_linking"),
    "NSW2U": ("online", "game_piracy"),
    "PELISPLUS": ("online", "streaming_linking"),
    "PINDUODUO": ("online", "marketplace"),
    "PRIVATE LAYER": ("infrastructure", "hosting"),
    "RAPIDGATOR": ("online", "cyberlocker"),
    "RUTRACKER": ("online", "torrent_index"),
    "SAVEFROM": ("online", "stream_ripping"),
    "SCI-HUB": ("online", "shadow_library"),
    "SHABAKATY": ("online", "streaming_linking"),
    "SHOPEE": ("online", "marketplace"),
    "SPIDER": ("online", "iptv"),
    "SQUITTER": ("infrastructure", "hosting"),
    "SSYOUTUBE": ("online", "stream_ripping"),
    "STREAMTAPE": ("online", "cyberlocker"),
    "TAOBAO": ("online", "marketplace"),
    "THEPIRATEBAY": ("online", "torrent_index"),
    "TORRENT GALAXY": ("online", "torrent_index"),
    "UNKNOWNCHEATS": ("online", "game_piracy"),
    "VEGAMOVIES": ("online", "streaming_linking"),
    "VIRTUAL SYSTEMS, LLC": ("infrastructure", "hosting"),
    "VK": ("online", "social_media"),
    "WECHAT (WEIXIN) E-COMMERCE ECOSYSTEM": ("online", "marketplace"),
    "WHMCS SMARTERS": ("infrastructure", "piracy_as_a_service"),
    "Y2MATE": ("online", "stream_ripping"),
    "YTS.MX": ("online", "torrent_index"),
}
# An entry with no identification line whose body names its own website ("as well as
# from its website, shabakaty.com"): that domain is listed, not a passing mention.
OWN_SITE_IN_TEXT = {("2023", "SHABAKATY"): ("shabakaty.com",), ("2022", "EGY.BEST"): ("egy.best",)}
LISTED_ROLES = ("nominated", "related", "own_site_in_text")

# Broad group of a USTR service type: alleged copyright piracy, alleged counterfeit
# trade (marketplaces), mixed-use platforms, infrastructure.
PIRACY_TYPES = {"torrent_index", "cyberlocker", "streaming_linking", "download_linking", "iptv", "stream_ripping",
                "shadow_library", "game_piracy", "piracy_as_a_service"}

# Wikidata classes of the lyrics and book frame (P31/P279*), and the comparison group
# each falls in. A shadow library is a subclass of digital library, so an item reached
# through shadow library is never put in the lawful group.
WD_CLASSES = {
    "Q21040941": ("shadow library", "shadow_library", "book_shadow"),
    "Q67131048": ("online lyrics database", "lyrics_site", "lyrics"),
    "Q212805": ("digital library", "digital_library", "book_lawful"),
    "Q139545757": ("ebook distribution platform", "ebook_platform", "book_lawful"),
    "Q139545768": ("digital book and audiobook distribution platform", "ebook_platform", "book_lawful"),
    "Q139660255": ("ebook streaming service", "ebook_platform", "book_lawful"),
}
WD_QUERY = """PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?item ?itemLabel ?class ?site WHERE {
  VALUES ?class { %s }
  ?item wdt:P31/wdt:P279* ?class .
  ?item wdt:P856 ?site .
  OPTIONAL { ?item rdfs:label ?itemLabel . FILTER(LANG(?itemLabel) = "en") }
}
""" % " ".join("wd:" + q for q in WD_CLASSES)

MANIFEST_COLS = ["source", "vintage", "source_url", "retrieved", "released", "section", "entry",
                 "service_type", "group", "role", "domain_listed", "registrable_root",
                 "root_note", "selection_reason"]
JOINED_COLS = ["registrable_root", "rank", "band", "status", "sources", "groups", "service_types",
               "vintages", "roles"]
COUNT_COLS = ["breakdown", "value", "roots", "excluded_reference_sample", "no_root",
              "not_in_100k", "in_100k", "failed", "answered", "refused", "rate",
              "wilson_low", "wilson_high", "expected_refused_by_band"]
BANDS = ((1000, "1-1k"), (10000, "1k-10k"), (50000, "10k-50k"), (100000, "50k-100k"))

DOMAIN_RE = re.compile(r"(?<![\w@/.-])((?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9])(?![\w-])",
                       re.IGNORECASE)
URL_RE = re.compile(r"https?://\S+|www\.\S+/\S*", re.IGNORECASE)


class FrameError(Exception):
    pass


# ---- USTR text ---------------------------------------------------------------------

def toc_entries(text):
    """Online-market entry names from a review's table of contents, in order."""
    lines = text.splitlines()
    out, inside = [], False
    for line in lines:
        s = line.strip()
        if re.match(r"^Online Markets\s*\.{3,}", s):
            inside = True
            continue
        if inside:
            if re.match(r"^Physical Markets\s*\.{3,}", s):
                return out
            m = re.match(r"^(.*?)\s*\.{3,}\s*\d+$", s)
            if m:
                out.append(m.group(1).strip())
    raise FrameError("no Online Markets / Physical Markets block in the table of contents")


def online_section(text):
    """The body text from the first online entry heading to the 'Physical Markets'
    heading (after the table of contents)."""
    lines = text.splitlines()
    toc_end = next(i for i, l in enumerate(lines) if re.match(r"^\s*Physical Markets\s*\.{3,}", l))
    body_end = next((i for i in range(toc_end + 1, len(lines)) if lines[i].strip() == "Physical Markets"), None)
    if body_end is None:
        raise FrameError("no Physical Markets heading in the body")
    return lines[toc_end + 1:body_end]


def split_entries(text):
    """{entry name: [lines]} for each online entry, by its heading line in the body."""
    names = toc_entries(text)
    lines = online_section(text)
    starts = []
    for name in names:
        idx = [i for i, l in enumerate(lines) if l.strip() == name]
        if not idx:
            raise FrameError(f"entry heading not found in the body: {name}")
        starts.append((idx[-1], name))  # the last match: the Online Markets body, after any earlier mention
    starts.sort()
    out = {}
    for k, (i, name) in enumerate(starts):
        j = starts[k + 1][0] if k + 1 < len(starts) else len(lines)
        out[name] = lines[i + 1:j]
    if [n for _, n in starts] != names:
        raise FrameError("entry headings are not in table-of-contents order")
    return out


def id_paragraph(lines):
    """The unindented identification lines under a heading ('Nominated as ...'), joined;
    a line broken after a hyphen is joined without a space."""
    out = []
    for line in lines:
        if not line.strip():
            if out:
                break
            continue
        if line.startswith("     "):  # an indented line starts the body text
            break
        out.append(line.strip())
    text = ""
    for part in out:
        text = text + part if text.endswith("-") else (text + " " + part if text else part)
    return text


def domains_in(text, psl):
    """Domain-like tokens whose last label is an ICANN TLD, in order, lower case,
    URLs left out (footnote sources are not listed services)."""
    text = URL_RE.sub(" ", text)
    out = []
    for m in DOMAIN_RE.finditer(text):
        d = m.group(1).lower().rstrip(".")
        if d.split(".")[-1] in psl[0] and d not in out:
            out.append(d)
    return out


def entry_domains(lines, psl, own_site=()):
    """[(domain, role)] of one entry: 'nominated' (before 'Related'), 'related' (after),
    'own_site_in_text' for a domain in own_site (the entry's own website, named only in
    its body text), and 'text_mention' for any other domain in the body text."""
    para = id_paragraph(lines)
    cut = re.search(r"Related (sites?|companies) includes?", para)
    head, tail = (para[:cut.start()], para[cut.start():]) if cut else (para, "")
    out, seen = [], set()
    for role, part in (("nominated", head), ("related", tail)):
        for d in domains_in(part, psl):
            if d not in seen:
                seen.add(d)
                out.append((d, role))
    body = []
    for line in lines:
        body.append(line.strip())
    joined = ""
    for part in body:
        joined = joined + part if joined.endswith("-") else joined + " " + part
    for d in domains_in(joined, psl):
        if d not in seen:
            seen.add(d)
            out.append((d, "own_site_in_text" if d in own_site else "text_mention"))
    return out


def ustr_rows(raw_dir, retrieved, psl):
    rows = []
    for vintage, (fname, url, released) in VINTAGES.items():
        path = os.path.join(raw_dir, fname)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for entry, lines in split_entries(text).items():
            if entry not in ENTRY_TYPES:
                raise FrameError(f"{vintage}: entry without a service type: {entry}")
            section, stype = ENTRY_TYPES[entry]
            group = "ustr_" + ("infrastructure" if section == "infrastructure" else
                               "piracy" if stype in PIRACY_TYPES else
                               "marketplace" if stype == "marketplace" else "mixed_platform")
            found = entry_domains(lines, psl, OWN_SITE_IN_TEXT.get((vintage, entry), ()))
            reason = f"online entry of the USTR {vintage} Review of Notorious Markets (alleged, not adjudicated)"
            if not found:
                rows.append(row("ustr", vintage, url, retrieved, released, section, entry, stype, group,
                                "no_domain_given", "", psl, reason))
            for d, role in found:
                rows.append(row("ustr", vintage, url, retrieved, released, section, entry, stype, group,
                                role, d, psl, reason))
    return rows


def row(source, vintage, url, retrieved, released, section, entry, stype, group, role, domain, psl, reason):
    root, note = root_of(domain, psl)
    return {"source": source, "vintage": vintage, "source_url": url, "retrieved": retrieved,
            "released": released, "section": section, "entry": entry, "service_type": stype,
            "group": group, "role": role, "domain_listed": domain, "registrable_root": root,
            "root_note": note, "selection_reason": reason}


def root_of(domain, psl):
    """Listed domain -> (registrable root under the ICANN PSL section, note). The note is
    'subdomain' when the listed host is below its root (the stored answer is the root's),
    'no_root' when the domain is itself a public suffix or not a host name."""
    if not domain:
        return "", "no_domain_given"
    root, _ = of.split_name(domain, psl)
    if not root:
        return "", "no_root"
    return root, ("" if root == es.strip_www(domain) else "subdomain")


# ---- Wikidata ------------------------------------------------------------------------

def wikidata_rows(raw_dir, psl):
    path = os.path.join(raw_dir, WIKIDATA_FILE)
    data = es.load_json(path)
    fetch = es.load_json(os.path.join(raw_dir, FETCH_FILE))
    wd = fetch["wikidata"]
    if wd.get("sha256") and es.sha256(path) != wd["sha256"]:
        raise FrameError(f"{path} is not the answer fetch.json records")
    retrieved = wd["fetched_utc"][:10]
    version, url = "wikidata-" + retrieved.replace("-", ""), wd.get("endpoint", ENDPOINTS["wdqs"])
    items = collections.defaultdict(lambda: {"label": "", "classes": set(), "sites": set()})
    for b in data["results"]["bindings"]:
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        it = items[qid]
        it["label"] = b.get("itemLabel", {}).get("value", "")
        it["classes"].add(b["class"]["value"].rsplit("/", 1)[-1])
        it["sites"].add(b["site"]["value"])
    rows = []
    for qid in sorted(items, key=lambda q: int(q[1:])):
        it = items[qid]
        classes = it["classes"]
        if "Q21040941" in classes:  # shadow library wins over digital library
            classes = {"Q21040941"} | (classes & {"Q67131048"})
        for cls in sorted(classes):
            cname, stype, group = WD_CLASSES[cls]
            # host -> True when some P856 value is the bare host (no path, or "/"); a
            # website given only with a path (google.com/publicdata) is a page on the
            # host, not the host itself, so its row gets root_note 'path'
            hosts = {}
            for site in sorted(it["sites"]):
                h = es.host_of(site)
                if h is not None:
                    hosts[h[0]] = hosts.get(h[0], False) or h[1] in ("", "/")
            reason = f"Wikidata item {qid} is an instance of {cls} ({cname}) or a subclass, with an official website (P856)"
            for host, bare in hosts.items():
                r = row("wikidata", version, url, retrieved, "", "online",
                        f"{qid} {it['label']}".strip(), stype, group, "p856", host, psl, reason)
                if not bare and r["root_note"] == "":
                    r["root_note"] = "path"
                rows.append(r)
    return rows


def wikidata_fetch(raw_dir, endpoint, attempts=8, wait=70, timeout=300, post=None, sleep=None, now=es.utc_now):
    """NETWORK. Ask the SPARQL endpoint for the lyrics and book frame once, store the
    answer as returned and record it in fetch.json (key 'wikidata', other keys kept).
    HTTP 429 and 5xx are retried, honouring Retry-After, at least `wait` s apart."""
    import time, urllib.error, urllib.parse, urllib.request
    sleep = sleep or time.sleep
    url = ENDPOINTS[endpoint]

    def default_post():
        body = urllib.parse.urlencode({"query": WD_QUERY}).encode("ascii")
        req = urllib.request.Request(url, data=body, headers={
            "User-Agent": es.USER_AGENT, "Accept": "application/sparql-results+json",
            "Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()

    post = post or default_post
    for attempt in range(1, attempts + 1):
        try:
            body = post()
            data = json.loads(body)
            data["results"]["bindings"]
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500 or attempt == attempts:
                raise FrameError(f"{url}: HTTP {e.code}") from None
            retry = e.headers.get("Retry-After", "") if e.headers else ""
            sleep(max(wait, int(retry) if retry.isdigit() else 0))
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
            if attempt == attempts:
                raise FrameError(f"{url}: {e}") from None
            sleep(wait)
    os.makedirs(raw_dir, exist_ok=True)
    path = os.path.join(raw_dir, WIKIDATA_FILE)
    with open(path, "wb") as f:
        f.write(body)
    with open(os.path.join(raw_dir, WIKIDATA_QUERY_FILE), "w", encoding="utf-8") as f:
        f.write(WD_QUERY)
    fpath = os.path.join(raw_dir, FETCH_FILE)
    run = es.load_json(fpath) if os.path.exists(fpath) else {}
    run["wikidata"] = {"endpoint": url, "fetched_utc": now(), "user_agent": es.USER_AGENT,
                       "query_file": WIKIDATA_QUERY_FILE, "bytes": len(body), "sha256": es.sha256(path),
                       "bindings": len(data["results"]["bindings"]), "attempts": attempt}
    tmp = fpath + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(run, f, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, fpath)
    return run["wikidata"]


def frame(raw_dir, psl_dir, out):
    psl = of.load_psl(psl_dir)
    fetch = es.load_json(os.path.join(raw_dir, FETCH_FILE))
    rows = ustr_rows(raw_dir, fetch["ustr"]["fetched_utc"][:10], psl) + wikidata_rows(raw_dir, psl)
    write_csv(out, MANIFEST_COLS, rows)
    return rows


# ---- join ----------------------------------------------------------------------------

def band(rank):
    for top, name in BANDS:
        if rank <= top:
            return name
    raise ValueError(rank)


def answer_status(rec):
    """A stored answer -> 'refused', 'allowed' or 'failed'. Only a clean 200 answer with
    can_fetch true or false counts; anything else is a failure, never allowed."""
    if rec["error"] or rec["http_status"] != "200":
        return "failed"
    if rec["can_fetch"] == "true":
        return "allowed"
    if rec["can_fetch"] == "false":
        return "refused"
    return "failed"


def load_names(path):
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["run_id"] != RUN_ID:
                raise FrameError(f"{path}: unexpected run_id {r['run_id']}")
            out[r["name"]] = {"rank": int(r["rank"]), "status": answer_status(r)}
    return out


def load_sample(path):
    if not path:
        return set()
    with open(path, newline="", encoding="utf-8") as f:
        return {r["name"] for r in csv.DictReader(f)}


def base_rates(names):
    """Share refused per band and overall, over every stored answer (the published
    population figure; no single name's answer can be read from it)."""
    n, k = collections.Counter(), collections.Counter()
    for rec in names.values():
        if rec["status"] not in ("refused", "allowed"):  # a failure is no answer
            continue
        b = band(rec["rank"])
        n[b] += 1
        n["all"] += 1
        if rec["status"] == "refused":
            k[b] += 1
            k["all"] += 1
    return {b: k[b] / n[b] for b in n}


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return "", ""
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def root_status(root, names, sample):
    if not root:
        return "no_root"
    if root in sample:
        return "reference_sample"
    if root not in names:
        return "not_in_100k"
    return names[root]["status"]


def join(manifest_rows, names, sample):
    """-> (joined rows without reference-sample roots, count rows)."""
    rates = base_rates(names)
    by_root = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in manifest_rows:
        key = r["registrable_root"] or f"(none:{r['domain_listed'] or r['entry']})"
        for col in ("source", "vintage", "role"):
            by_root[key][col].add(r[col])
        if r["role"] != "text_mention":  # a passing mention is no group membership
            by_root[key]["group"].add(r["group"])
            by_root[key]["service_type"].add(r["service_type"])
    joined = []
    for key in sorted(by_root):
        root = "" if key.startswith("(none:") else key
        st = root_status(root, names, sample)
        if st in ("reference_sample", "no_root"):
            continue
        a = by_root[key]
        rank = names[root]["rank"] if root in names else ""
        joined.append({"registrable_root": root, "rank": rank, "band": band(rank) if rank else "",
                       "status": st, "sources": ";".join(sorted(a["source"])),
                       "groups": ";".join(sorted(a["group"])) or "ustr_text_mention_only",
                       "service_types": ";".join(sorted(a["service_type"])),
                       "vintages": ";".join(sorted(a["vintage"])), "roles": ";".join(sorted(a["role"]))})
    counts = []
    for breakdown, value, pred in breakdowns(manifest_rows):
        roots = {r["registrable_root"] or f"(none:{r['domain_listed'] or r['entry']})" for r in manifest_rows if pred(r)}
        counts.append(count_row(breakdown, value, roots, names, sample, rates))
    return joined, counts


def breakdowns(rows):
    """(breakdown, value, predicate) for every count the write-up reports."""
    ustr = lambda r: r["source"] == "ustr"
    listed = lambda r: ustr(r) and r["role"] in LISTED_ROLES
    ustr_roots = {r["registrable_root"] for r in rows if listed(r) and r["registrable_root"]}
    # roots some row lists as the service's own registrable domain: not only through a
    # subdomain host (pan.baidu.com stands for baidu.com, which the stored answer is
    # about) and not only through a page on the host (google.com/publicdata)
    own = {r["registrable_root"] for r in rows if r["registrable_root"] and r["root_note"] == ""}
    out = [("all", "frame", lambda r: listed(r) or r["source"] == "wikidata"),
           ("all", "ustr_listed", listed),
           ("all", "ustr_nominated", lambda r: ustr(r) and r["role"] == "nominated"),
           ("all", "ustr_text_mention_only", lambda r: ustr(r) and r["role"] == "text_mention"
            and r["registrable_root"] not in ustr_roots),
           ("all", "wikidata", lambda r: r["source"] == "wikidata")]
    for v in sorted({r["vintage"] for r in rows if ustr(r)}):
        out.append(("ustr_vintage", v, lambda r, v=v: listed(r) and r["vintage"] == v))
    # per root: the latest vintage that lists it, and whether any vintage nominates it
    last, nominated = {}, set()
    for r in rows:
        if listed(r) and r["registrable_root"]:
            last[r["registrable_root"]] = max(last.get(r["registrable_root"], ""), r["vintage"])
            if r["role"] == "nominated":
                nominated.add(r["registrable_root"])
    for v in sorted(set(last.values())):
        out.append(("ustr_last_listed", v, lambda r, v=v: listed(r) and last.get(r["registrable_root"]) == v))
    for v in sorted(set(last.values())):
        out.append(("ustr_nominated_last_listed", v, lambda r, v=v: listed(r) and r["registrable_root"] in nominated
                    and last.get(r["registrable_root"]) == v))
    out.append(("ustr_nominated_last_listed", "2023_or_later", lambda r: listed(r) and r["registrable_root"] in nominated
                and last.get(r["registrable_root"], "") >= "2023"))
    out.append(("ustr_nominated_last_listed", "2022_or_earlier", lambda r: listed(r) and r["registrable_root"] in nominated
                and last.get(r["registrable_root"], "") <= "2022"))
    out.append(("ustr_role", "ever_nominated", lambda r: listed(r) and r["registrable_root"] in nominated))
    out.append(("ustr_role", "related_or_own_site_only", lambda r: listed(r) and r["registrable_root"]
                and r["registrable_root"] not in nominated))
    for s in ("online", "infrastructure"):
        out.append(("ustr_section", s, lambda r, s=s: listed(r) and r["section"] == s))
    for g in sorted({r["group"] for r in rows}):
        if g.startswith("ustr_"):
            out.append(("group", g, lambda r, g=g: listed(r) and r["group"] == g))
        else:
            out.append(("group", g, lambda r, g=g: r["group"] == g))
    for t in sorted({r["service_type"] for r in rows if ustr(r)}):
        out.append(("ustr_service_type", t, lambda r, t=t: listed(r) and r["service_type"] == t))
    for t in sorted({r["service_type"] for r in rows if r["source"] == "wikidata"}):
        out.append(("wikidata_service_type", t, lambda r, t=t: r["source"] == "wikidata" and r["service_type"] == t))
    for g in sorted({r["group"] for r in rows}):
        out.append(("group_own_root", g, lambda r, g=g: r["group"] == g and (listed(r) or r["source"] == "wikidata")
                    and r["registrable_root"] in own))
    for g in sorted({r["group"] for r in rows if r["source"] == "wikidata"}):
        out.append(("wikidata_group_not_in_ustr", g, lambda r, g=g: r["source"] == "wikidata" and r["group"] == g
                    and r["registrable_root"] not in ustr_roots))
        out.append(("wikidata_group_also_in_ustr", g, lambda r, g=g: r["source"] == "wikidata" and r["group"] == g
                    and r["registrable_root"] in ustr_roots))
    return out


def count_row(breakdown, value, roots, names, sample, rates):
    c = collections.Counter(root_status("" if k.startswith("(none:") else k, names, sample) for k in roots)
    in_100k = c["refused"] + c["allowed"] + c["failed"]
    answered = c["refused"] + c["allowed"]
    lo, hi = wilson(c["refused"], answered)
    expected = sum(rates[band(names[k]["rank"])] for k in roots
                   if k in names and k not in sample and names[k]["status"] in ("refused", "allowed"))
    return {"breakdown": breakdown, "value": value, "roots": len(roots) - c["reference_sample"],
            # only the overall rows say how many reference-sample names were left out, so
            # the finer rows give no hint which sample name is in the frame
            "excluded_reference_sample": c["reference_sample"] if breakdown == "all" else "",
            "no_root": c["no_root"],
            "not_in_100k": c["not_in_100k"], "in_100k": in_100k, "failed": c["failed"],
            "answered": answered, "refused": c["refused"],
            "rate": fmt(c["refused"] / answered) if answered else "",
            "wilson_low": fmt(lo), "wilson_high": fmt(hi), "expected_refused_by_band": fmt(expected, 2)}


def fmt(x, nd=4):
    return "" if x == "" else f"{x:.{nd}f}"


# ---- files -----------------------------------------------------------------------------

def write_csv(path, cols, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def manifest(raw_dir, out):
    """raw_dir.sha256 in sha256sum format, paths relative to data/raw/."""
    base = os.path.basename(os.path.normpath(raw_dir))
    lines = [f"{es.sha256(os.path.join(raw_dir, n))}  {base}/{n}\n"
             for n in sorted(os.listdir(raw_dir), key=str.lower) if os.path.isfile(os.path.join(raw_dir, n))]
    with open(out, "w", encoding="utf-8") as f:
        f.writelines(lines)
    return len(lines)


def cmd_manifest(a):
    out = a.out or os.path.normpath(a.raw_dir) + ".sha256"
    print(f"wrote {out}: {manifest(a.raw_dir, out)} files")


def cmd_wikidata_fetch(a):
    run = wikidata_fetch(a.raw_dir, a.endpoint)
    print(f"{a.raw_dir}/{WIKIDATA_FILE}: {run['bindings']} bindings from {run['endpoint']} "
          f"at {run['fetched_utc']} ({run['attempts']} attempts)")


def cmd_frame(a):
    rows = frame(a.raw_dir, a.psl_dir or es.latest_raw_dir(of.PSL_PREFIX), a.out)
    print(f"wrote {a.out}: {len(rows)} rows")


def cmd_join(a):
    sample = load_sample(a.sample)
    joined, counts = join(read_csv(a.manifest), load_names(a.names), sample)
    leaked = [r for r in joined if r["registrable_root"] in sample]
    if leaked:  # never expected: join drops them
        raise FrameError("a reference-sample name reached the joined file")
    write_csv(a.out_joined, JOINED_COLS, joined)
    write_csv(a.out_counts, COUNT_COLS, counts)
    print(f"wrote {a.out_joined}: {len(joined)} roots; {a.out_counts}: {len(counts)} rows")


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("wikidata-fetch", help="NETWORK: the lyrics and book frame from a Wikidata SPARQL endpoint")
    c.add_argument("--raw-dir", required=True)
    c.add_argument("--endpoint", choices=sorted(ENDPOINTS), default="wdqs")
    c.set_defaults(func=cmd_wikidata_fetch)
    c = sub.add_parser("manifest", help="raw dir -> <raw-dir>.sha256 (sha256sum format)")
    c.add_argument("--raw-dir", required=True)
    c.add_argument("--out", help="default: <raw-dir>.sha256")
    c.set_defaults(func=cmd_manifest)
    c = sub.add_parser("frame", help="stored USTR text + Wikidata answer -> manifest (offline)")
    c.add_argument("--raw-dir", required=True)
    c.add_argument("--psl-dir", help="default: the latest data/raw/psl-YYYYMMDD/")
    c.add_argument("--out", default=MANIFEST)
    c.set_defaults(func=cmd_frame)
    c = sub.add_parser("join", help="manifest + stored answers -> joined roots and counts (offline)")
    c.add_argument("--manifest", default=MANIFEST)
    c.add_argument("--names", default=NAMES)
    c.add_argument("--sample", default=SAMPLE)
    c.add_argument("--out-joined", default=JOINED)
    c.add_argument("--out-counts", default=COUNTS)
    c.set_defaults(func=cmd_join)
    return p


def main(argv):
    a = parser().parse_args(argv)
    try:
        a.func(a)
    except (FrameError, es.RunError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
