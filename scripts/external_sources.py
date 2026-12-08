"""External sources (Wikidata only, so far) joined to the Tranco list.

The matching rule is study/external-sources.md (v1); this file applies it.

Usage (stdlib only, run with python3 -I; every path has a repo-relative default):
  python3 -I scripts/external_sources.py dump --date YYYYMMDD [--raw-dir data/raw/wikidata-p856all-YYYYMMDD]
      NETWORK. The dump route: streams the Wikidata JSON dump of that date
      (dumps.wikimedia.org, about 157 GB gzip; never stored) and keeps, per entity
      with P856, its P856 and P31 statements with ranks (p856.jsonl.gz), plus the
      published checksum list (sha1sums.txt) and fetch.json. Complete only when the
      stream's SHA-1 equals the published one. A dropped connection resumes; a run
      that stopped starts over. A complete run is left untouched.
  python3 -I scripts/external_sources.py fetch [--raw-dir data/raw/wikidata-p856-YYYYMMDD]
      NETWORK. The exact-URL route (the 2026-11-13 run): asks WDQS for wdt:P856
      (official website) in batches of 100
      Tranco names, 2 s apart; stores each response as batch-NNNNN.json plus
      fetch.json (the run record). Resumes: stored batches are not asked again,
      and without --raw-dir the latest incomplete run is resumed. Retries back
      off and honour Retry-After; a batch failing all its attempts stops the
      run with a non-zero exit. A complete run is left untouched.
  python3 -I scripts/external_sources.py manifest [--raw-dir ...]
      -> data/raw/<run>.sha256 (sha256sum format)
  python3 -I scripts/external_sources.py columns [--raw-dir ...] [--out ...]
      -> data/derived/wikidata-columns.csv, one row per Tranco name:
         wd_match_kind (root/path/subdomain/empty), wd_qids, wd_n_items, wd_p31;
         and data/derived/wikidata-columns.json, the raw run it came from
  python3 -I scripts/external_sources.py coverage [--columns ...] [--raw-dir ...]
      -> study/external-coverage.csv: this source's rows (one per rank band
         and 'all') replaced, other sources' rows kept
  python3 -I scripts/external_sources.py compare --old ... --new ... [--names ...] [--lost-out ...]
      two columns files -> kind changes, root names lost, the new kind of each listed name
  python3 -I scripts/external_sources.py owi-names --columns ... --out ... [--scores ...]
      the OpenWebIndex domain_scores.jsonl.gz (default: data/raw/openwebindex-a362477b/)
      -> the names it lists that are not root in --columns, for compare --names
--raw-dir defaults to the latest data/raw/wikidata-p856all-YYYYMMDD/, or, with no dump
run, the latest data/raw/wikidata-p856-YYYYMMDD/ (dump: wikidata-p856all-<dump date>; fetch:
the latest incomplete run under wikidata-p856-, else today, UTC).
"""
import csv, glob, hashlib, json, os, re, sys, unicodedata, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRANCO = os.path.join(ROOT, "inputs/tranco/tranco_PY2NJ-top100k.csv")
RAW_PREFIX = os.path.join(ROOT, "data/raw/wikidata-p856-")
DUMP_PREFIX = os.path.join(ROOT, "data/raw/wikidata-p856all-")
COLUMNS_OUT = os.path.join(ROOT, "data/derived/wikidata-columns.csv")
# The name of a P856 raw run, either route, as a columns file's provenance records it.
RAW_RUN_RE = r"wikidata-p856(all)?-[0-9]{8}"
# The OpenWebIndex domain trust list, snapshot of 2026-10-24: a cross-check only, never a source.
OWI_RAW = "data/raw/openwebindex-a362477b"
SOURCE = "wikidata-p856"
KINDS = ("root", "path", "subdomain")  # best first
WD_COLS = ["rank", "domain", "wd_match_kind", "wd_qids", "wd_n_items", "wd_p31"]
ENTITY = "http://www.wikidata.org/entity/"
MAX_WAIT = 300.0  # seconds: cap on a retry wait, Retry-After included
MAX_CELL = 1 << 30  # csv field size limit while reading a columns file back
DUMP_BASE = "https://dumps.wikimedia.org/wikidatawiki/entities/"
RECORDS = "p856.jsonl.gz"  # dump route: one record per entity with P856
SUMS = "sha1sums.txt"  # dump route: the published checksum list, as fetched
RANKS = ("preferred", "normal", "deprecated")
SNAKS = ("value", "somevalue", "novalue")


class RunError(Exception):
    """A stored run or input that must not be used; the message says why."""


def host_of(url):
    """URL -> (host, path) with the host lower-cased, port and one trailing dot
    dropped, IDNA-encoded (punycode); None if the host is unusable. No 'www.'
    is stripped here. Query and fragment are ignored. Invisible format characters
    (Unicode category Cf: zero-width space, word joiner, LRM, BOM, soft hyphen) are
    dropped first: WDQS drops them from P856 IRIs and the dump keeps them. A URL with
    a user part (an '@' before the host) is an e-mail address: None."""
    url = "".join(c for c in url if unicodedata.category(c) != "Cf").strip()
    if "://" not in url:
        url = "//" + url
    try:
        parts = urllib.parse.urlsplit(url)
        host = parts.hostname  # lower-cased, port and brackets gone
    except ValueError:
        return None
    if "@" in parts.netloc:
        return None  # a user part: an e-mail address (mailto:x@y, http://x@y), not a website
    if host and host.endswith("."):
        host = host[:-1]
    if not host or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in host):
        return None
    try:
        host = host.encode("idna").decode("ascii").lower()
    except UnicodeError:
        return None
    return host, parts.path


def strip_www(host):
    return host[4:] if host.startswith("www.") else host


def normalise(url):
    """URL -> (host, path) under the matching rule, or None if the host is unusable:
    host_of, then exactly one leading 'www.' stripped."""
    h = host_of(url)
    return None if h is None else (strip_www(h[0]), h[1])


def match_host(host, path, names):
    """(host from host_of, path) -> (tranco name, match_kind) or None.

    The host as given is tried first (so listed www. names such as www.gov.uk
    match), then with one 'www.' stripped, then its listed suffixes, longest first.
    """
    kind = "root" if path in ("", "/") else "path"
    if host in names:
        return host, kind
    bare = strip_www(host)
    if bare in names:
        return bare, kind
    labels = bare.split(".")
    for i in range(1, len(labels)):
        suffix = ".".join(labels[i:])
        if suffix in names:
            return suffix, "subdomain"
    return None


def match(url, names):
    """URL -> (tranco name, match_kind) or None. `names` is a set of Tranco names."""
    h = host_of(url)
    return None if h is None else match_host(h[0], h[1], names)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_tranco(path):
    """[(rank, name)], checked: not empty, ranks 1..N in order, names distinct.
    Blank lines are skipped."""
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for lineno, r in enumerate(csv.reader(f), 1):
                if not r or r == [""]:
                    continue
                if len(r) != 2 or not r[1]:
                    raise RunError(f"{path}:{lineno}: expected 'rank,domain', got {r!r}")
                rows.append((int(r[0]), r[1]))
    except (UnicodeDecodeError, ValueError, csv.Error) as e:
        raise RunError(f"{path}: unreadable Tranco list ({e})") from None
    if not rows:
        raise RunError(f"{path}: empty Tranco list")
    if [r for r, _ in rows] != list(range(1, len(rows) + 1)):
        raise RunError(f"{path}: ranks are not 1..{len(rows)} in order")
    if len({n for _, n in rows}) != len(rows):
        raise RunError(f"{path}: duplicate names")
    return rows


def run_dirs(prefix=RAW_PREFIX):
    return sorted(d for d in glob.glob(prefix + "[0-9]" * 8) if os.path.isdir(d))


def latest_raw_dir(prefix=RAW_PREFIX):
    dirs = run_dirs(prefix)
    if not dirs:
        raise RunError(f"no raw run matches {prefix}YYYYMMDD; pass --raw-dir")
    return dirs[-1]


def run_complete(raw_dir):
    try:
        return bool(load_json(os.path.join(raw_dir, "fetch.json")).get("complete"))
    except (RunError, OSError):
        return False


def latest_wikidata_dir(prefixes=(RAW_PREFIX, DUMP_PREFIX)):
    """The latest complete P856 run of the last prefix that has one: the dump route,
    then the exact-URL route. Not by date across routes: a dump is dated when Wikimedia
    started it, so an older-dated dump run still supersedes a newer exact-URL run. A run
    still streaming or stopped is passed over; with no complete run at all, the latest
    run of the last prefix that has one (so the caller reports it incomplete)."""
    for p in reversed(prefixes):
        done = [d for d in run_dirs(p) if run_complete(d)]
        if done:
            return done[-1]
    for p in reversed(prefixes):
        dirs = run_dirs(p)
        if dirs:
            return dirs[-1]
    raise RunError(f"no raw run matches {' or '.join(p + 'YYYYMMDD' for p in prefixes)}; pass --raw-dir")


def default_fetch_dir(prefix=RAW_PREFIX, today=None):
    """The latest incomplete run under prefix, to resume; else prefix + today (UTC)."""
    import datetime
    for d in reversed(run_dirs(prefix)):
        try:
            run = load_json(os.path.join(d, "fetch.json"))
        except (RunError, OSError):
            continue
        if not run.get("complete"):
            return d
    today = today or datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d")
    return prefix + today


def batch_path(raw_dir, i):
    return os.path.join(raw_dir, f"batch-{i:05d}.json")


def load_json(path):
    try:
        with open(path, "rb") as f:
            return json.loads(f.read().decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise RunError(f"{path}: not valid UTF-8 JSON ({e})") from None


def parse_response(body, where):
    """WDQS JSON bytes -> the bindings list; RunError naming `where` otherwise."""
    try:
        bindings = json.loads(body.decode("utf-8"))["results"]["bindings"]
    except (UnicodeDecodeError, ValueError, KeyError, TypeError) as e:
        raise RunError(f"{where}: not a WDQS JSON response ({e!r})") from None
    if not isinstance(bindings, list):
        raise RunError(f"{where}: results.bindings is not a list")
    return bindings


def load_batch(path):
    with open(path, "rb") as f:
        return parse_response(f.read(), path)


def read_run(raw_dir):
    """The run record fetch.json, checked complete with every batch file present
    (on the dump route: the records file present, with the hash the run recorded,
    and the dump's SHA-1 equal to the published one)."""
    run = load_json(os.path.join(raw_dir, "fetch.json"))
    if not run.get("complete"):
        raise RunError(f"{raw_dir}: fetch.json says the run is not complete; rerun it")
    if is_dump(run):
        check_dump(raw_dir, run)
        return run
    missing = [i for i in range(run["n_batches"]) if not os.path.exists(batch_path(raw_dir, i))]
    if missing:
        raise RunError(f"{raw_dir}: batch files missing: {missing[:10]}")
    return run


def is_dump(run):
    return isinstance(run, dict) and run.get("route") == "dump"


def records_path(raw_dir):
    return os.path.join(raw_dir, RECORDS)


def check_dump(raw_dir, run):
    """A complete dump run: records and checksum list present, the records file's
    hash the recorded one, the streamed dump's SHA-1 the published one."""
    for path in (records_path(raw_dir), os.path.join(raw_dir, SUMS)):
        if not os.path.exists(path):
            raise RunError(f"{raw_dir}: {os.path.basename(path)} missing")
    if sha256(records_path(raw_dir)) != run.get("records_sha256"):
        raise RunError(f"{records_path(raw_dir)}: its sha256 is not the one fetch.json recorded")
    if not run.get("dump_sha1") or run.get("dump_sha1") != run.get("published_sha1"):
        raise RunError(f"{raw_dir}: the streamed dump's SHA-1 is not the published one")


ITEM_QID = re.compile(r"^Q[1-9][0-9]*$")


def qid(iri):
    return iri[len(ENTITY):] if iri.startswith(ENTITY) else iri


def qid_key(q):
    return (len(q), q)  # Q9 before Q10


def provenance(raw_dir):
    """What a columns file came from: the raw run's name, finish time and record hash."""
    run = read_run(raw_dir)
    return {"source": SOURCE, "raw_run": os.path.basename(os.path.normpath(raw_dir)),
            "finished_utc": run["finished_utc"],
            "fetch_json_sha256": sha256(os.path.join(raw_dir, "fetch.json"))}


def provenance_path(columns_path):
    return os.path.splitext(columns_path)[0] + ".json"


def write_provenance(columns_path, raw_dir):
    with open(provenance_path(columns_path), "w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(provenance(raw_dir), indent=1, sort_keys=True) + "\n")


def wikidata_columns(raw_dir, tranco_path):
    """One row per Tranco name (WD_COLS), plus counts of what did not match."""
    run = read_run(raw_dir)
    tranco = load_tranco(tranco_path)
    if sha256(tranco_path) != run["tranco_sha256"]:
        raise RunError(f"{tranco_path} is not the list the run in {raw_dir} asked about")
    names = {n for _, n in tranco}
    if is_dump(run):
        found, stats = dump_matches(raw_dir, names)
        return build_rows(tranco, found), stats
    # name -> kind -> item -> set of P31 ids
    found = {}
    stats = {"bindings": 0, "unmatched": 0, "bad_host": 0, "non_item": 0}
    for i in range(run["n_batches"]):
        for b in load_batch(batch_path(raw_dir, i)):
            stats["bindings"] += 1
            if not ITEM_QID.match(qid(b["item"]["value"])):
                # a property (P...) or lexeme (L...) entity whose P856 is the site: it
                # describes an identifier for the site, not the site, so it is no match
                stats["non_item"] += 1
                continue
            h = host_of(b["u"]["value"])
            if h is None:
                stats["bad_host"] += 1
                continue
            m = match_host(h[0], h[1], names)
            if m is None:
                stats["unmatched"] += 1
                continue
            name, kind = m
            p31 = b.get("p31", {}).get("value", "")
            items = found.setdefault(name, {}).setdefault(kind, {})
            items.setdefault(qid(b["item"]["value"]), set()).update(qid(t) for t in p31.split("|") if t)
    return build_rows(tranco, found), stats


def build_rows(tranco, found):
    """found (name -> kind -> item -> set of P31 ids) -> WD_COLS rows, best kind per name."""
    rows = []
    for rank, name in tranco:
        kinds = found.get(name)
        if not kinds:
            rows.append([rank, name, "", "", "", ""])
            continue
        kind = next(k for k in KINDS if k in kinds)
        items = kinds[kind]
        p31 = set().union(*items.values())
        rows.append([rank, name, kind, ";".join(sorted(items, key=qid_key)), len(items),
                     ";".join(sorted(p31, key=qid_key))])
    return rows


DUMP_STATS = ("entities", "statements", "unmatched", "bad_host", "non_item", "matched_deprecated",
              "matched_hidden_by_preferred", "names_hidden_only", "root_names_hidden_only")


def check_statements(sts, where):
    """A stored statement list: [[rank, snaktype, value], ...] with known ranks and snaks."""
    if not isinstance(sts, list):
        raise RunError(f"{where}: statements are not a list")
    for st in sts:
        if not (isinstance(st, list) and len(st) == 3):
            raise RunError(f"{where}: not a [rank, snaktype, value] statement: {st!r}")
        if st[0] not in RANKS:
            raise RunError(f"{where}: unexpected rank {st[0]!r}")
        if st[1] not in SNAKS:
            raise RunError(f"{where}: unexpected snak type {st[1]!r}")
    return sts


def truthy(sts):
    """The truthy rule on one item's statements of one property, as wdt: gives them:
    deprecated dropped; if any preferred statement is left (of any snak type), only
    preferred ones, else normal ones. Returns (kept, dropped) value statements."""
    best = "preferred" if any(r == "preferred" for r, _, _ in sts) else "normal"
    kept = [s for s in sts if s[0] == best and s[1] == "value"]
    dropped = [s for s in sts if s[0] != best and s[1] == "value"]
    return kept, dropped


def dump_matches(raw_dir, names):
    """The stored records -> (name -> kind -> item -> set of P31 ids, stats), truthy values only.

    Matches reachable only through a dropped value are counted, never kept: a
    deprecated value, or a normal one hidden by a preferred statement."""
    import gzip
    stats = dict.fromkeys(DUMP_STATS, 0)
    found, hidden = {}, {}
    path = records_path(raw_dir)
    with gzip.open(path, "rb") as f:
        for lineno, line in enumerate(f, 1):
            where = f"{path}:{lineno}"
            try:
                rec = json.loads(line)
                item, p856, p31 = rec["id"], rec["p856"], rec["p31"]
            except (UnicodeDecodeError, ValueError, KeyError, TypeError):
                raise RunError(f"{where}: not a P856 record") from None
            check_statements(p856, where)
            check_statements(p31, where)
            stats["entities"] += 1
            values = [s for s in p856 if s[1] == "value"]
            stats["statements"] += len(values)
            if not isinstance(item, str) or not ITEM_QID.match(item):
                stats["non_item"] += len(values)  # a property or lexeme entity, as on the exact-URL route
                continue
            kept, dropped = truthy(p856)
            types = {v for _, _, v in truthy(p31)[0] if isinstance(v, str)}
            for st in kept + dropped:
                u = st[2]
                h = host_of(u) if isinstance(u, str) else None
                if h is None:
                    stats["bad_host"] += 1
                    continue
                m = match_host(h[0], h[1], names)
                if m is None:
                    stats["unmatched"] += 1
                    continue
                name, kind = m
                if st in kept:
                    found.setdefault(name, {}).setdefault(kind, {})[item] = types
                elif st[0] == "deprecated":
                    stats["matched_deprecated"] += 1
                else:
                    stats["matched_hidden_by_preferred"] += 1
                    hidden.setdefault(name, set()).add(kind)
    for name, kinds in hidden.items():
        if name not in found:
            stats["names_hidden_only"] += 1
            stats["root_names_hidden_only"] += "root" in kinds
    return found, stats


class big_cells:
    """csv's field size limit raised to MAX_CELL inside the block, then restored: a
    hosting name's wd_qids cell can pass the 128 KiB default."""

    def __enter__(self):
        self.old = csv.field_size_limit(MAX_CELL)

    def __exit__(self, *exc):
        csv.field_size_limit(self.old)


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "claude-domain-info-study/1.0 (research)"
QUERY = """SELECT ?u ?item (GROUP_CONCAT(DISTINCT STR(?t); separator="|") AS ?p31)
WHERE {
  VALUES ?u { %s }
  ?item wdt:P856 ?u .
  OPTIONAL { ?item wdt:P31 ?t }
} GROUP BY ?u ?item"""


def variants(name):
    """The exact P856 values asked for a name: {http,https}://{name,www.name}{,/},
    and the same with the Unicode form of a punycode name."""
    hosts = [name]
    if "xn--" in name:
        try:
            u = name.encode("ascii").decode("idna")
            if u != name:
                hosts.append(u)
        except UnicodeError:
            pass
    return [f"{s}://{h}{t}" for h0 in hosts for h in (h0, "www." + h0)
            for s in ("http", "https") for t in ("", "/")]


def batch_query(names):
    return QUERY % " ".join(f"<{u}>" for n in names for u in variants(n))


def http_post(url, data, headers, timeout):
    import urllib.request
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def utc_now():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_atomic(path, data):
    tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def write_run(raw_dir, run):
    write_atomic(os.path.join(raw_dir, "fetch.json"),
                 (json.dumps(run, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))


def retry_wait_for(error, attempt, retry_wait):
    """Seconds before the next attempt: exponential backoff from retry_wait, raised to
    the server's Retry-After (seconds form) on 429 or 5xx, capped at MAX_WAIT."""
    wait = retry_wait * 2 ** (attempt - 1)
    code = getattr(error, "code", None)
    if code == 429 or (isinstance(code, int) and 500 <= code < 600):
        headers = getattr(error, "headers", None) or {}
        try:
            wait = max(wait, float(headers.get("Retry-After")))
        except (TypeError, ValueError):
            pass
    return min(wait, MAX_WAIT)


def stored_ok(path, log):
    """A batch file that exists and parses as a WDQS response; anything else is re-fetched."""
    if not os.path.exists(path):
        return False
    try:
        load_batch(path)
        return True
    except (RunError, OSError) as e:
        print(f"{path}: stored response unusable, fetching it again ({e})", file=log)
        return False


def fetch(tranco_path, raw_dir, batch_size=100, spacing=2.0, attempts=5, retry_wait=10.0,
          timeout=90, post=None, sleep=None, now=utc_now, log=None):
    """Ask WDQS batch by batch; store each response as raw_dir/batch-NNNNN.json.

    A batch whose file holds a valid response is not asked again. A batch that
    fails `attempts` times raises RunError naming it: the run stops, fetch.json
    stays incomplete, and a rerun resumes from that batch. Nothing is skipped.
    A run already complete is left byte for byte as it is.
    """
    import time
    post = post or http_post
    sleep = sleep or time.sleep
    log = log or sys.stderr
    tranco = load_tranco(tranco_path)
    n_batches = (len(tranco) + batch_size - 1) // batch_size
    os.makedirs(raw_dir, exist_ok=True)
    run_path = os.path.join(raw_dir, "fetch.json")
    want = {"source": SOURCE, "endpoint": ENDPOINT, "user_agent": USER_AGENT, "query": QUERY,
            "tranco_file": os.path.basename(tranco_path), "tranco_sha256": sha256(tranco_path),
            "n_names": len(tranco), "batch_size": batch_size, "n_batches": n_batches}
    if os.path.exists(run_path):
        run = load_json(run_path)
        diff = [k for k in want if run.get(k) != want[k]]
        if diff:
            raise RunError(f"{raw_dir} holds a different run ({', '.join(diff)} differ); use another --raw-dir")
    else:
        run = dict(want, started_utc=now(), finished_utc=None, complete=False)
        write_run(raw_dir, run)
    todo = [i for i in range(n_batches) if not stored_ok(batch_path(raw_dir, i), log)]
    if not todo and run.get("complete"):
        return run  # nothing to do: fetch.json and its hash stay as they are
    headers = {"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json",
               "Content-Type": "application/x-www-form-urlencoded"}
    asked = 0
    for i in todo:
        path = batch_path(raw_dir, i)
        chunk = tranco[i * batch_size:(i + 1) * batch_size]
        data = urllib.parse.urlencode({"query": batch_query([n for _, n in chunk])}).encode()
        if asked:
            sleep(spacing)
        last = None
        for attempt in range(1, attempts + 1):
            asked += 1
            try:
                body = post(ENDPOINT, data, headers, timeout)
                parse_response(body, f"batch {i} response")
                write_atomic(path, body)
                break
            except Exception as e:  # noqa: BLE001 - any failure counts as a failed attempt
                last = e
                print(f"batch {i} attempt {attempt}/{attempts} failed: {e!r}", file=log)
                wait = retry_wait_for(e, attempt, retry_wait)
                if hasattr(e, "close"):  # an HTTPError holds the response open
                    e.close()
                if attempt < attempts:
                    sleep(wait)
        else:
            raise RunError(f"batch {i} (ranks {chunk[0][0]}-{chunk[-1][0]}) failed after {attempts} attempts: "
                           f"{last!r}; {raw_dir} is incomplete, rerun fetch with --raw-dir {raw_dir} to resume")
    run.update(finished_utc=now(), complete=True)
    write_run(raw_dir, run)
    return run


FILTER = '"P856"'  # the byte string a dump line must hold to be parsed at all
FILTER_DESC = ('lines holding "P856" are parsed; an entity whose claims hold P856 gives one record: '
               'id, P856 and P31 statements as [rank, snaktype, value]')


def dump_urls(date, base=None):
    """(dump URL, checksum list URL) of the Wikidata JSON dump of `date` (YYYYMMDD)."""
    base = (base or DUMP_BASE) + f"{date}/"
    return base + f"wikidata-{date}-all.json.gz", base + f"wikidata-{date}-sha1sums.txt"


def http_get(url, start, timeout):
    """GET url from byte `start` on (a Range request when start > 0); the open response."""
    import urllib.request
    headers = {"User-Agent": USER_AGENT}
    if start:
        headers["Range"] = f"bytes={start}-"
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout)


def snak_value(snak, prop):
    """A main snak -> its value: the URL string for P856, the item id for P31; None
    for a somevalue or novalue snak, or a value of another shape."""
    if snak.get("snaktype") != "value":
        return None
    v = (snak.get("datavalue") or {}).get("value")
    if prop == "P31":
        return v.get("id") if isinstance(v, dict) else None
    return v if isinstance(v, str) else None


def statements(claims, prop):
    out = []
    for st in claims.get(prop) or []:
        snak = st.get("mainsnak") or {}
        out.append([st.get("rank"), snak.get("snaktype"), snak_value(snak, prop)])
    return out


class DumpFilter:
    """Fed the dump's compressed bytes in order: hashes them (SHA-1), inflates them
    (every gzip member), splits lines and writes one record per entity with P856 to
    `out`. finish() checks the stream ended where a whole dump ends."""

    def __init__(self, out):
        import zlib
        self.zlib, self.out = zlib, out
        self.sha1 = hashlib.sha1()
        self.z = zlib.decompressobj(31)
        self.tail = b""
        self.opened = self.closed = False
        self.stats = {"compressed_bytes": 0, "bytes": 0, "gzip_members": 1, "lines": 0, "entities": 0,
                      "filter_lines": 0, "records": 0, "p856_statements": 0}

    def feed(self, data):
        self.sha1.update(data)
        self.stats["compressed_bytes"] += len(data)
        parts = []
        try:
            while data:
                if self.z.eof:
                    self.z = self.zlib.decompressobj(31)
                    self.stats["gzip_members"] += 1
                parts.append(self.z.decompress(data))
                data = self.z.unused_data if self.z.eof else b""
        except self.zlib.error as e:
            raise RunError(f"the dump does not inflate at compressed byte {self.stats['compressed_bytes']}: {e}") from None
        text = b"".join(parts)
        self.stats["bytes"] += len(text)
        lines = (self.tail + text).split(b"\n")
        self.tail = lines.pop()
        for line in lines:
            self.line(line)

    def line(self, line):
        self.stats["lines"] += 1
        s = line.strip()
        if not self.opened:
            if s != b"[":
                raise RunError(f"the dump does not start with '[' (got {s[:40]!r})")
            self.opened = True
            return
        if self.closed:
            if s:
                raise RunError(f"dump line {self.stats['lines']}: text after the closing ']'")
            return
        if s == b"]":
            self.closed = True
            return
        if not s:
            return
        self.stats["entities"] += 1
        if FILTER.encode() not in s:
            return
        self.stats["filter_lines"] += 1
        try:
            entity = json.loads(s[:-1] if s.endswith(b",") else s)
        except (UnicodeDecodeError, ValueError) as e:
            raise RunError(f"dump line {self.stats['lines']}: not JSON ({e})") from None
        claims = entity.get("claims") if isinstance(entity, dict) else None
        if not isinstance(claims, dict) or not claims.get("P856"):
            return  # "P856" only in a qualifier, a reference or a text
        rec = {"id": entity.get("id"), "p856": statements(claims, "P856"), "p31": statements(claims, "P31")}
        check_statements(rec["p856"], f"dump line {self.stats['lines']} ({rec['id']})")
        check_statements(rec["p31"], f"dump line {self.stats['lines']} ({rec['id']})")
        self.out.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n")
        self.stats["records"] += 1
        self.stats["p856_statements"] += len(rec["p856"])

    def finish(self):
        if self.tail:
            self.line(self.tail)
            self.tail = b""
        if not self.z.eof:
            raise RunError("the dump's last gzip member is cut off")
        if not self.closed:
            raise RunError("the dump has no closing ']'")
        return self.sha1.hexdigest()


def get_all(url, get, attempts, retry_wait, timeout, sleep, log):
    """A small file, whole, with retries."""
    for attempt in range(1, attempts + 1):
        try:
            r = get(url, 0, timeout)
            try:
                return r.read()
            finally:
                r.close()
        except Exception as e:  # noqa: BLE001 - any failure counts as a failed attempt
            print(f"{url} attempt {attempt}/{attempts} failed: {e!r}", file=log)
            if attempt == attempts:
                raise RunError(f"{url} failed after {attempts} attempts: {e!r}") from None
            sleep(retry_wait_for(e, attempt, retry_wait))


def published_sha1(sums, name):
    for line in sums.decode("utf-8", "replace").splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == name and re.fullmatch(r"[0-9a-f]{40}", parts[0]):
            return parts[0]
    raise RunError(f"the checksum list names no SHA-1 for {name}")


CONTENT_RANGE = re.compile(r"bytes (\d+)-(\d+)/(\d+)")


def stream(url, feed, get, chunk, attempts, retry_wait, timeout, sleep, log, progress, now_s):
    """Read url whole into feed(bytes), in order. A dropped connection is resumed with
    a Range request from the next byte; `attempts` failures in a row with no byte
    read raise RunError. A data error raised by feed (RunError) is never retried.
    Returns the byte count, checked against the length the server first gave."""
    offset, total, fails = 0, None, 0
    started, next_report = now_s(), progress
    while True:
        try:
            r = get(url, offset, timeout)
            try:
                status = getattr(r, "status", None)
                if offset == 0:
                    if status != 200:
                        raise IOError(f"HTTP {status} for the first read")
                    total = int(r.headers["Content-Length"])
                else:
                    m = CONTENT_RANGE.fullmatch((r.headers.get("Content-Range") or "").strip())
                    if status != 206 or not m or int(m.group(1)) != offset or int(m.group(3)) != total:
                        raise IOError(f"HTTP {status}, Content-Range {r.headers.get('Content-Range')!r}: "
                                      f"not a resumed read from byte {offset} of {total}")
                while True:
                    data = r.read(chunk)
                    if not data:
                        break
                    try:
                        feed(data)
                    except RunError:
                        raise
                    except Exception as e:  # noqa: BLE001 - not the network: the chunk may be half fed
                        raise RunError(f"processing the dump failed at byte {offset}: {e!r}") from e
                    offset += len(data)
                    fails = 0
                    if progress and offset >= next_report:
                        rate = offset / max(now_s() - started, 1e-9)
                        print(f"{offset / 1e9:.1f} of {total / 1e9:.1f} GB, {rate / 1e6:.1f} MB/s, "
                              f"about {(total - offset) / rate / 3600:.1f} h left", file=log, flush=True)
                        next_report += progress
            finally:
                r.close()
            if offset == total:
                return offset
            raise IOError(f"the response ended at byte {offset} of {total}")
        except RunError:
            raise
        except Exception as e:  # noqa: BLE001 - a network failure: resume
            fails += 1
            print(f"dump read failed at byte {offset} (try {fails}/{attempts}): {e!r}", file=log, flush=True)
            if fails >= attempts:
                raise RunError(f"the dump read failed {attempts} times in a row at byte {offset}: {e!r}") from None
            sleep(retry_wait_for(e, fails, retry_wait))


def dump_want(tranco_path, tranco, date, base):
    url, sums_url = dump_urls(date, base)
    return {"source": SOURCE, "route": "dump", "dump_date": date, "dump_url": url, "sha1sums_url": sums_url,
            "user_agent": USER_AGENT, "filter": FILTER_DESC, "tranco_file": os.path.basename(tranco_path),
            "tranco_sha256": sha256(tranco_path), "n_names": len(tranco)}


def dump(tranco_path, raw_dir, date, get=None, sleep=None, now=utc_now, now_s=None, log=None, chunk=1 << 20,
         attempts=8, retry_wait=10.0, timeout=120, base=None, progress=1 << 30):
    """Stream the Wikidata JSON dump of `date` once, keeping one record per entity with
    P856, under raw_dir. Nothing of the dump is stored but the records and the
    checksum list. The run is complete only when the stream's SHA-1 equals the
    published one and the dump ended whole. A dropped connection is resumed; a run
    that stopped is started over (a stream cannot resume across processes). A
    complete run is left byte for byte as it is."""
    import gzip, time
    get = get or http_get
    sleep = sleep or time.sleep
    now_s = now_s or time.monotonic
    log = log or sys.stderr
    if not re.fullmatch(r"20[0-9]{6}", str(date)):
        raise RunError(f"dump date must be YYYYMMDD, got {date!r}")
    tranco = load_tranco(tranco_path)
    want = dump_want(tranco_path, tranco, date, base)
    run_path = os.path.join(raw_dir, "fetch.json")
    if os.path.exists(run_path):
        run = load_json(run_path)
        diff = [k for k in want if run.get(k) != want[k]]
        if diff:
            raise RunError(f"{raw_dir} holds a different run ({', '.join(diff)} differ); use another --raw-dir")
        if run.get("complete"):
            check_dump(raw_dir, run)
            return run
        print(f"{raw_dir}: an earlier run stopped; starting the stream over", file=log)
    os.makedirs(raw_dir, exist_ok=True)
    run = dict(want, started_utc=now(), finished_utc=None, complete=False)
    write_run(raw_dir, run)
    sums = get_all(want["sha1sums_url"], get, attempts, retry_wait, timeout, sleep, log)
    write_atomic(os.path.join(raw_dir, SUMS), sums)
    expected = published_sha1(sums, want["dump_url"].rsplit("/", 1)[1])
    part = records_path(raw_dir) + ".part"
    with open(part, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as out:
        filt = DumpFilter(out)
        n = stream(want["dump_url"], filt.feed, get, chunk, attempts, retry_wait, timeout, sleep, log,
                   progress, now_s)
        got = filt.finish()
    if got != expected:
        raise RunError(f"the streamed dump's SHA-1 is {got}, the published one {expected}; {raw_dir} is incomplete")
    os.replace(part, records_path(raw_dir))
    run.update(published_sha1=expected, dump_sha1=got, dump_bytes=n, stats=filt.stats,
               records_sha256=sha256(records_path(raw_dir)), finished_utc=now(), complete=True)
    write_run(raw_dir, run)
    return run


def manifest(raw_dir, out=None):
    """raw_dir.sha256: sha256sum lines, paths relative to the raw dir's parent."""
    read_run(raw_dir)
    raw_dir = os.path.normpath(raw_dir)
    parent = os.path.dirname(raw_dir)
    out = out or raw_dir + ".sha256"
    files = []
    for d, _, fs in os.walk(raw_dir):
        files += [os.path.join(d, f) for f in fs if not f.endswith(".part") and f != ".DS_Store"]
    rel = sorted(os.path.relpath(p, parent) for p in files)
    with open(out, "w", newline="") as f:
        f.writelines(f"{sha256(os.path.join(parent, r))}  {r}\n" for r in rel)
    return out, len(rel)


BANDS = [("1-1000", 1, 1000), ("1001-10000", 1001, 10000), ("10001-50000", 10001, 50000),
         ("50001-100000", 50001, 100000)]
BAND_ORDER = {b: i for i, b in enumerate([b for b, _, _ in BANDS] + ["all"])}
COVERAGE_COLS = ["source", "source_version", "run_date", "band", "names", "root", "root_share",
                 "path", "subdomain"]


def coverage(columns_path, raw_dir, source=SOURCE):
    """Rows of study/external-coverage.csv for one source: every band, then 'all'.

    Version and date come from the stored run (directory name, fetch.json's
    finished_utc), never from the clock, so a rerun gives the same bytes. The
    columns file must have been made from that same run (its .json sidecar).
    """
    prov_path = provenance_path(columns_path)
    try:
        prov = load_json(prov_path)
    except FileNotFoundError:
        raise RunError(f"{prov_path} missing: rerun columns, which records the raw run") from None
    if prov != provenance(raw_dir):
        raise RunError(f"{columns_path} was made from {prov.get('raw_run')} "
                       f"(finished {prov.get('finished_utc')}), not from {raw_dir}; rerun columns")
    run = read_run(raw_dir)
    version = os.path.basename(os.path.normpath(raw_dir))
    run_date = run["finished_utc"][:10]
    with open(columns_path, newline="", encoding="utf-8") as f, big_cells():
        r = csv.reader(f)
        header = next(r, None)
        if header != WD_COLS:
            raise RunError(f"{columns_path}: header is {header}, expected {WD_COLS}")
        names = [(int(row[0]), row[2]) for row in r]
    out = []
    for band, lo, hi in BANDS + [("all", 1, float("inf"))]:
        kinds = [k for rank, k in names if lo <= rank <= hi]
        n = len(kinds)
        root = kinds.count("root")
        out.append([source, version, run_date, band, n, root, f"{root / n:.4f}" if n else "",
                    kinds.count("path"), kinds.count("subdomain")])
    return out


def merge_coverage(path, rows, source=SOURCE):
    """The coverage table with `source`'s rows replaced by `rows` and every other
    source's rows kept, sorted by source, then band."""
    kept = []
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            r = csv.reader(f)
            header = next(r, None)
            if header != COVERAGE_COLS:
                raise RunError(f"{path}: header is {header}, expected {COVERAGE_COLS}")
            kept = [row for row in r if row and row[0] != source]
    merged = kept + [[str(v) for v in row] for row in rows]
    return sorted(merged, key=lambda row: (row[0], BAND_ORDER.get(row[3], len(BAND_ORDER)), row[3]))


def read_kinds(columns_path):
    """A columns file -> [(rank, name, kind, [qid, ...])], header checked."""
    with open(columns_path, newline="", encoding="utf-8") as f, big_cells():
        r = csv.reader(f)
        header = next(r, None)
        if header != WD_COLS:
            raise RunError(f"{columns_path}: header is {header}, expected {WD_COLS}")
        out = []
        for lineno, row in enumerate(r, 2):
            if len(row) != len(WD_COLS) or row[2] not in ("",) + KINDS:
                raise RunError(f"{columns_path}:{lineno}: not a columns row: {row[:3]!r}")
            out.append((int(row[0]), row[1], row[2], row[3].split(";") if row[3] else []))
    return out


def read_name_list(path):
    """One name per line; blank lines and '#' comments skipped; names lower-cased."""
    with open(path, encoding="utf-8") as f:
        names = [l.strip().lower() for l in f if l.strip() and not l.lstrip().startswith("#")]
    if len(set(names)) != len(names):
        raise RunError(f"{path}: duplicate names")
    return names


COMPARE_COLS = ["rank", "domain", "old_kind", "new_kind", "old_qids", "new_qids"]


def compare(old_path, new_path, listed=None):
    """Two columns files over the same Tranco list -> a report dict:
    `transitions` {(old kind, new kind): names}, `lost_root` rows (COMPARE_COLS) for
    names that were `root` and are not now, `root_items_changed` (root in both, other
    items), `gained_root`, and for `listed` names, how many have each new kind
    (`listed_kinds`; '' is no match) and how many are not in the Tranco list."""
    from collections import Counter
    old, new = read_kinds(old_path), read_kinds(new_path)
    if [(r, n) for r, n, _, _ in old] != [(r, n) for r, n, _, _ in new]:
        raise RunError(f"{old_path} and {new_path} do not list the same names in the same order")
    rep = {"transitions": Counter(), "lost_root": [], "root_items_changed": 0, "gained_root": 0}
    by_name = {}
    for (rank, name, ok, oq), (_, _, nk, nq) in zip(old, new):
        rep["transitions"][(ok, nk)] += 1
        by_name[name] = nk
        if ok == "root" and nk != "root":
            rep["lost_root"].append([rank, name, ok, nk, ";".join(oq), ";".join(nq)])
        elif ok == "root" and set(oq) != set(nq):
            rep["root_items_changed"] += 1
        elif ok != "root" and nk == "root":
            rep["gained_root"] += 1
    if listed is not None:
        rep["listed_kinds"] = Counter(by_name[n] for n in listed if n in by_name)
        rep["listed_not_in_tranco"] = sum(1 for n in listed if n not in by_name)
    return rep


def cmd_compare(a):
    listed = read_name_list(a.names) if a.names else None
    rep = compare(a.old, a.new, listed)
    label = lambda k: k or "none"  # noqa: E731
    print("old kind -> new kind: names")
    for (ok, nk), n in sorted(rep["transitions"].items(), key=lambda kv: (label(kv[0][0]), label(kv[0][1]))):
        print(f"  {label(ok):>9} -> {label(nk):<9} {n}")
    print(f"root lost {len(rep['lost_root'])}, root gained {rep['gained_root']}, "
          f"root in both with other items {rep['root_items_changed']}")
    if listed is not None:
        print(f"listed names {len(listed)}: " + ", ".join(f"{label(k)} {v}" for k, v in sorted(
            rep["listed_kinds"].items(), key=lambda kv: label(kv[0]))) + f", not in Tranco {rep['listed_not_in_tranco']}")
    if a.lost_out:
        write_csv(a.lost_out, COMPARE_COLS, rep["lost_root"])
        print(f"wrote {a.lost_out}")


def owi_names(scores_path, columns_path):
    """The OpenWebIndex cross-check list (a check, never a source): every Tranco name of
    `columns_path` that the OpenWebIndex `domain_scores.jsonl.gz` lists as a
    `registered_domain` and that is not `root` there, in rank order."""
    import gzip
    listed = set()
    with gzip.open(scores_path, "rt", encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            try:
                d = json.loads(line).get("registered_domain")
                if not isinstance(d, str) or not d.strip(" .") or "/" in d:
                    raise ValueError("no registered_domain")
                listed.add(d.strip().rstrip(".").encode("idna").decode("ascii").lower())
            except (ValueError, UnicodeError, AttributeError) as e:
                raise RunError(f"{scores_path}:{lineno}: no usable registered_domain ({e})") from None
    return [name for _, name, kind, _ in read_kinds(columns_path) if name in listed and kind != "root"]


def cmd_owi_names(a):
    names = owi_names(a.scores, a.columns)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(f"# OpenWebIndex-listed names not root in {os.path.basename(os.path.dirname(a.columns))}/"
                f"{os.path.basename(a.columns)}; scores sha256 {sha256(a.scores)}\n")
        f.writelines(n + "\n" for n in names)
    print(f"wrote {a.out}: {len(names)} names")


def cmd_coverage(a):
    raw_dir = a.raw_dir or latest_wikidata_dir()
    rows = coverage(a.columns, raw_dir)
    write_csv(a.out, COVERAGE_COLS, merge_coverage(a.out, rows))
    print(f"wrote {a.out}")
    for row in rows:
        print(f"{row[3]:>13} | {row[4]:6} names | root {row[5]:6} ({row[6] or '-'}) | path {row[7]} | subdomain {row[8]}")


def cmd_fetch(a):
    raw_dir = a.raw_dir or default_fetch_dir()
    run = fetch(a.tranco, raw_dir, batch_size=a.batch_size, spacing=a.spacing, attempts=a.attempts,
                retry_wait=a.retry_wait, timeout=a.timeout)
    print(f"{raw_dir}: {run['n_batches']} batches, complete (finished {run['finished_utc']})")


def cmd_dump(a):
    raw_dir = a.raw_dir or DUMP_PREFIX + a.date
    run = dump(a.tranco, raw_dir, a.date, attempts=a.attempts, retry_wait=a.retry_wait, timeout=a.timeout)
    names = {n for _, n in load_tranco(a.tranco)}
    found, stats = dump_matches(raw_dir, names)
    print(f"{raw_dir}: complete (finished {run['finished_utc']}); {run['stats']['records']} entities with P856 "
          f"of {run['stats']['entities']}; {len(found)} names matched")
    print(", ".join(f"{k} {v}" for k, v in stats.items()))


def cmd_manifest(a):
    raw_dir = a.raw_dir or latest_wikidata_dir()
    out, n = manifest(raw_dir, a.out)
    print(f"wrote {out}: {n} files")


def cmd_columns(a):
    raw_dir = a.raw_dir or latest_wikidata_dir()
    rows, stats = wikidata_columns(raw_dir, a.tranco)
    write_csv(a.out, WD_COLS, rows)
    write_provenance(a.out, raw_dir)
    by = {k: sum(1 for r in rows if r[2] == k) for k in KINDS}
    print(f"wrote {a.out}: {len(rows)} rows from {raw_dir}; " + ", ".join(f"{k} {v}" for k, v in by.items())
          + "; " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in stats.items()))


LATEST_HELP = ("default: the latest data/raw/wikidata-p856all-YYYYMMDD/; with no dump run, "
               "the latest wikidata-p856-YYYYMMDD/")


def parser():
    import argparse
    p = argparse.ArgumentParser(prog="external_sources.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("dump", help="NETWORK: stream the Wikidata JSON dump, keep the P856 entities")
    c.add_argument("--date", required=True, help="the dump's date, YYYYMMDD (a folder of %s)" % DUMP_BASE)
    c.add_argument("--tranco", default=TRANCO)
    c.add_argument("--raw-dir", help="default: data/raw/wikidata-p856all-<date>/")
    c.add_argument("--attempts", type=int, default=8, help="failed reads in a row before the run stops")
    c.add_argument("--retry-wait", type=float, default=10.0,
                   help="seconds before the first retry, doubling after (max %d s)" % MAX_WAIT)
    c.add_argument("--timeout", type=float, default=120.0, help="client timeout per read, seconds")
    c.set_defaults(func=cmd_dump)
    c = sub.add_parser("fetch", help="NETWORK: ask WDQS, store each batch's response")
    c.add_argument("--tranco", default=TRANCO)
    c.add_argument("--raw-dir", help="default: the latest incomplete data/raw/wikidata-p856-YYYYMMDD/, "
                                     "else data/raw/wikidata-p856-<today UTC>/")
    c.add_argument("--batch-size", type=int, default=100)
    c.add_argument("--spacing", type=float, default=2.0, help="seconds between requests")
    c.add_argument("--attempts", type=int, default=5, help="tries per batch before the run stops")
    c.add_argument("--retry-wait", type=float, default=10.0,
                   help="seconds before the first retry, doubling after (max %d s)" % MAX_WAIT)
    c.add_argument("--timeout", type=float, default=90.0)
    c.set_defaults(func=cmd_fetch)
    c = sub.add_parser("manifest", help="raw run -> data/raw/<run>.sha256")
    c.add_argument("--raw-dir", help=LATEST_HELP)
    c.add_argument("--out", help="default: <raw-dir>.sha256")
    c.set_defaults(func=cmd_manifest)
    c = sub.add_parser("columns", help="raw run -> one row per Tranco name")
    c.add_argument("--raw-dir", help=LATEST_HELP)
    c.add_argument("--tranco", default=TRANCO)
    c.add_argument("--out", default=COLUMNS_OUT, help="its provenance goes next to it, as .json")
    c.set_defaults(func=cmd_columns)
    c = sub.add_parser("coverage", help="per-name columns -> coverage by rank band")
    c.add_argument("--columns", default=COLUMNS_OUT)
    c.add_argument("--raw-dir", help="the run the columns came from (version, date); default: the latest")
    c.add_argument("--out", default=os.path.join(ROOT, "study/external-coverage.csv"))
    c.set_defaults(func=cmd_coverage)
    c = sub.add_parser("compare", help="two columns files -> kind changes, root names lost, listed names' kinds")
    c.add_argument("--old", required=True, help="the earlier columns file (copy it aside before columns overwrites it)")
    c.add_argument("--new", required=True)
    c.add_argument("--names", help="a list of names, one per line: report each one's kind in --new")
    c.add_argument("--lost-out", help="write the names root in --old and not in --new here (CSV)")
    c.set_defaults(func=cmd_compare)
    c = sub.add_parser("owi-names", help="OpenWebIndex scores + a columns file -> listed names not root there "
                                         "(a cross-check list for compare --names)")
    c.add_argument("--scores", default=os.path.join(ROOT, OWI_RAW, "domain_scores.jsonl.gz"))
    c.add_argument("--columns", required=True, help="the columns file to check against (the exact-URL run's)")
    c.add_argument("--out", required=True)
    c.set_defaults(func=cmd_owi_names)
    return p


def main(argv):
    a = parser().parse_args(argv)
    try:
        a.func(a)
    except RunError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
