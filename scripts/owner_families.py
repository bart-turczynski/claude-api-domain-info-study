"""Owner families: the Tranco names grouped by organization.

The rule is study/owner-families.md; this file applies it. Helpers (retry, atomic
writes, run record, Wikidata truthy rule) come from external_sources and
wikidata_facts, read-only.

Usage (stdlib only, run with python3 -I; every path has a repo-relative default):
  python3 -I scripts/owner_families.py psl-fetch [--raw-dir data/raw/psl-YYYYMMDD]
      NETWORK, one request. Stores public_suffix_list.dat and fetch.json.
      A complete copy is left untouched.
  python3 -I scripts/owner_families.py fetch [--raw-dir data/raw/wikidata-owners-YYYYMMDD]
      NETWORK. Reads data/derived/wikidata-columns.csv (its .json sidecar must match
      the P856 raw run, --p856-raw-dir, default the run it names), then asks WDQS in
      two stages, 2 s apart: P127/P749 statements of the matched items
      (owners-NNNNN.json, 100 items) and en/mul labels of their owners
      (labels-NNNNN.json, 200), plus fetch.json. Owners are never asked for their
      own owners (one hop). Resumes like wikidata_facts.py fetch.
  python3 -I scripts/owner_families.py classes-fetch [--raw-dir ...] [--classes-dir data/raw/wikidata-owner-classes-YYYYMMDD]
      NETWORK. Asks WDQS which P749 parents of the matched items are a state,
      government, executive branch or ministry (P31/P279*), classes-NNNNN.json
      (200 parents) plus fetch.json. Resumes like fetch.
  python3 -I scripts/owner_families.py manifest --raw-dir ...
      -> <raw-dir>.sha256 (sha256sum format), for an owners run or a PSL copy
  python3 -I scripts/owner_families.py columns [--raw-dir ...] [--classes-dir ...] [--psl-dir ...] [--columns ...] [--out ...]
      -> data/derived/owner-families.csv, one row per name of the columns file,
         its .json sidecar and data/derived/owner-families.sha256. Wikidata families:
         names under one P749 parent (state parents dropped), never chained
  python3 -I scripts/owner_families.py summary [--families ...] [--names ...] [--out ...]
      -> study/owner-families.csv, one row per view and large-family handling
  python3 -I scripts/owner_families.py families --out FILE [--families ...] [--names ...] [--raw-dir ...] [--psl-dir ...] [--facts ...]
      -> a Markdown listing for the hand look: the largest families, and the split ones
--raw-dir, --classes-dir and --psl-dir default to the latest data/raw/wikidata-owners-YYYYMMDD/,
data/raw/wikidata-owner-classes-YYYYMMDD/ and data/raw/psl-YYYYMMDD/ (fetch and
classes-fetch: the latest incomplete run, else today, UTC).
"""
import collections, csv, json, os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I leaves it off
import external_sources as es  # noqa: E402
import wikidata_facts as wf  # noqa: E402

RunError = es.RunError
ROOT = es.ROOT
RAW_PREFIX = os.path.join(ROOT, "data/raw/wikidata-owners-")
PSL_PREFIX = os.path.join(ROOT, "data/raw/psl-")
PSL_URL = "https://publicsuffix.org/list/public_suffix_list.dat"
PSL_FILE = "public_suffix_list.dat"
FAMILIES_OUT = os.path.join(ROOT, "data/derived/owner-families.csv")
NAMES = os.path.join(ROOT, "data/derived/domaininfo-names.csv")
SUMMARY_OUT = os.path.join(ROOT, "study/owner-families.csv")
SOURCE = "wikidata-owners"
PSL_SOURCE = "psl"
OWNER_PROPS = ("P127", "P749")
STAGES = ("owners", "labels")
QUERIES = {"owners": wf.statements_query(OWNER_PROPS), "labels": wf.QUERIES["labels"]}
BATCH_SIZES = {"owners": 100, "labels": 200}
CLASS_PREFIX = os.path.join(ROOT, "data/raw/wikidata-owner-classes-")
CLASS_SOURCE = "wikidata-owner-classes"
PARENT_PROPS = ("P749",)  # the Wikidata family rule reads P749 only; fetch keeps asking both
STATE_CLASSES = ("Q7275", "Q7188", "Q35798", "Q192350")  # state, government, executive branch, ministry
CLASS_QUERY = wf.PREFIXES + """PREFIX wdt: <http://www.wikidata.org/prop/direct/>
SELECT DISTINCT ?item ?class WHERE {
  VALUES ?item { %s }
  VALUES ?class { """ + " ".join("wd:" + c for c in STATE_CLASSES) + """ }
  ?item wdt:P31/wdt:P279* ?class .
}"""
CLASS_BATCH = 200
BASES = ("parent", "anchor", "item", "several-parents", "several-anchors")
CDN = re.compile(r"^(.+)(static|media|cdn|img|apis|assets|usercontent)$")
LARGE = 50  # a family of more names than this is large
FAMILY_COLS = ["rank", "domain", "registrable", "label", "family_label", "n_label",
               "wd_qids", "wd_owners", "wd_basis", "family_wd", "n_wd"]
VIEWS = ("label", "wikidata", "combined")
SUMMARY_COLS = ["owners_run", "classes_run", "psl_run", "view", "large", "names", "refused", "share_names",
                "families", "names_in_families", "refused_in_families", "families_any_refused",
                "families_all_refused", "families_split", "large_families", "names_in_large",
                "units", "units_refused_any", "share_units_any", "units_refused_all",
                "share_units_all", "share_units_mean"]


class UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


# ---- Public Suffix List --------------------------------------------------------

def ascii_rule(rule):
    """A PSL rule with each Unicode label in its punycode (xn--) form."""
    return ".".join(l if l.isascii() else "xn--" + l.encode("punycode").decode("ascii")
                    for l in rule.split("."))


def parse_psl(text):
    """PSL text -> (rules, exceptions), ICANN section only, ASCII form. A list
    without both ICANN section markers is refused (a cut-off download)."""
    rules, exceptions, section, ended = set(), set(), False, False
    for line in text.splitlines():
        line = line.strip()
        if "===BEGIN ICANN DOMAINS===" in line:
            section = True
        elif "===END ICANN DOMAINS===" in line:
            section, ended = False, True
        elif section and line and not line.startswith("//"):
            rule = line.split()[0].lower()
            if rule.startswith("!"):
                exceptions.add(ascii_rule(rule[1:]))
            else:
                rules.add(ascii_rule(rule))
    if not rules:
        raise RunError("no ICANN rules in the Public Suffix List")
    if not ended:
        raise RunError("the Public Suffix List has no END ICANN DOMAINS marker; cut off?")
    return rules, exceptions


def suffix_len(labels, psl):
    """Number of trailing labels that form the public suffix (PSL algorithm)."""
    rules, exceptions = psl
    n = len(labels)
    for i in range(n):
        if ".".join(labels[i:]) in exceptions:
            return n - i - 1
    for i in range(n):
        if ".".join(labels[i:]) in rules or (i + 1 < n and "*." + ".".join(labels[i + 1:]) in rules):
            return n - i
    return 1  # an unlisted ending: the implicit '*' rule


def split_name(name, psl):
    """Tranco name -> (registrable domain, label), ('', '') when the name, after one
    leading 'www.' is dropped, is itself a public suffix."""
    labels = es.strip_www(name.lower()).split(".")
    if not all(labels):
        return "", ""
    k = suffix_len(labels, psl)
    if len(labels) <= k:
        return "", ""
    return ".".join(labels[-k - 1:]), labels[-k - 1]


def read_psl_run(psl_dir):
    """fetch.json of a stored PSL copy, checked complete and matching its file."""
    run = es.load_json(os.path.join(psl_dir, "fetch.json"))
    if run.get("source") != PSL_SOURCE or not run.get("complete"):
        raise RunError(f"{psl_dir}: not a complete PSL copy")
    path = os.path.join(psl_dir, PSL_FILE)
    if not os.path.exists(path) or es.sha256(path) != run.get("sha256"):
        raise RunError(f"{path}: missing or not the file fetch.json records")
    return run


def load_psl(psl_dir):
    read_psl_run(psl_dir)
    with open(os.path.join(psl_dir, PSL_FILE), encoding="utf-8") as f:
        return parse_psl(f.read())


def http_get(url, headers, timeout):
    import urllib.request
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def psl_fetch(psl_dir, get=None, now=es.utc_now, timeout=60):
    """Download the PSL once into psl_dir, which must be missing or empty. A complete
    copy is left as it is; anything else there (a copy failing its hash, another
    run) is refused, never overwritten."""
    if os.path.isdir(psl_dir) and os.listdir(psl_dir):
        try:
            return read_psl_run(psl_dir)
        except (RunError, FileNotFoundError) as e:
            raise RunError(f"{psl_dir} is not empty and holds no usable PSL copy ({e}); "
                           f"use another --raw-dir") from None
    body = (get or http_get)(PSL_URL, {"User-Agent": es.USER_AGENT}, timeout)
    try:
        parse_psl(body.decode("utf-8"))
    except UnicodeDecodeError as e:
        raise RunError(f"{PSL_URL}: not UTF-8 ({e})") from None
    os.makedirs(psl_dir, exist_ok=True)
    path = os.path.join(psl_dir, PSL_FILE)
    es.write_atomic(path, body)
    run = {"source": PSL_SOURCE, "url": PSL_URL, "user_agent": es.USER_AGENT, "fetched_utc": now(),
           "bytes": len(body), "sha256": es.sha256(path), "complete": True}
    es.write_run(psl_dir, run)
    return run


# ---- owners run ------------------------------------------------------------------

def stage_path(raw_dir, stage, i):
    return os.path.join(raw_dir, f"{stage}-{i:05d}.json")


def parse_owners(bindings, where):
    """Bindings of the owners query -> {item: {"to": qid or None, "props": {P: [(rank, qid or None)]}}}."""
    out = {}
    for b in bindings:
        item = wf.item_of(b, where)
        rec = out.setdefault(item, {"to": None, "props": {}})
        if "to" in b:
            m = wf.ITEM_IRI.match(b["to"].get("value", ""))
            rec["to"] = m.group(1) if m else b["to"].get("value", "")
            continue
        prop = b.get("prop", {}).get("value")
        rank = b.get("rank", {}).get("value")
        if prop not in OWNER_PROPS or rank not in (wf.PREFERRED, wf.NORMAL, wf.DEPRECATED):
            raise RunError(f"{where}: unexpected binding (property {prop!r}, rank {rank!r})")
        v = b.get("v")
        m = wf.ITEM_IRI.match(v.get("value", "")) if v and v.get("type") == "uri" else None
        rec["props"].setdefault(prop, []).append((rank, m.group(1) if m else None))
    return out


def new_stats():
    return dict.fromkeys(["items", "items_redirected", "items_with_owners", "owners",
                          "deprecated_dropped", "hidden_by_preferred", "non_value_snaks"], 0)


def resolve_owners(bindings, items, stats, props=OWNER_PROPS):
    """Owners-stage bindings -> {item: sorted truthy values of `props`, united}.
    A redirected item, or one with no row, has none."""
    parsed = parse_owners(bindings, "owners stage")
    owners = {}
    for item in items:
        rec = parsed.get(item)
        if rec is not None and rec["to"] is not None:
            stats["items_redirected"] += 1
            owners[item] = []
            continue
        vals = set()
        for p in props:
            vals.update(wf.truthy(rec["props"].get(p, []), stats) if rec else [])
        owners[item] = sorted(vals, key=es.qid_key)
    return owners


def owner_ids(owners):
    return sorted({o for os_ in owners.values() for o in os_}, key=es.qid_key)


def read_run(raw_dir):
    """fetch.json of an owners run, checked complete with every stage file present."""
    run = es.load_json(os.path.join(raw_dir, "fetch.json"))
    if not run.get("complete"):
        raise RunError(f"{raw_dir}: fetch.json says the run is not complete; rerun fetch to resume")
    if run.get("source") != SOURCE or set(run.get("stages", {})) != set(STAGES):
        raise RunError(f"{raw_dir}: not a {SOURCE} run")
    missing = [os.path.basename(stage_path(raw_dir, s, i)) for s in STAGES
               for i in range(run["stages"][s]["n_batches"]) if not os.path.exists(stage_path(raw_dir, s, i))]
    if missing:
        raise RunError(f"{raw_dir}: stage files missing: {missing[:10]}")
    return run


def load_stage(raw_dir, run, stage):
    bindings = []
    for i in range(run["stages"][stage]["n_batches"]):
        bindings += es.load_batch(stage_path(raw_dir, stage, i))
    return bindings


def ask_stage(raw_dir, stage, ids, batch_size, post, sleep, spacing, attempts, retry_wait,
              timeout, log, asked, later=None, query=None, resume="fetch with --raw-dir"):
    """As wikidata_facts.ask_stage, with this file's queries (or `query`)."""
    headers = {"User-Agent": es.USER_AGENT, "Accept": "application/sparql-results+json",
               "Content-Type": "application/x-www-form-urlencoded"}
    for i in range((len(ids) + batch_size - 1) // batch_size):
        path = stage_path(raw_dir, stage, i)
        if es.stored_ok(path, log):
            continue
        if later:
            raise RunError(f"{stage} batch {i} is missing or unusable, but the {later} stage was already "
                           f"built from it; start a new run with another --raw-dir")
        chunk = ids[i * batch_size:(i + 1) * batch_size]
        data = urllib.parse.urlencode({"query": (query or QUERIES[stage]) % " ".join("wd:" + q for q in chunk)}).encode()
        if asked:
            sleep(spacing)
        last = None
        for attempt in range(1, attempts + 1):
            asked += 1
            try:
                body = post(es.ENDPOINT, data, headers, timeout)
                es.parse_response(body, f"{stage} batch {i} response")
                es.write_atomic(path, body)
                break
            except Exception as e:  # noqa: BLE001 - any failure counts as a failed attempt
                last = e
                print(f"{stage} batch {i} attempt {attempt}/{attempts} failed: {e!r}", file=log)
                wait = es.retry_wait_for(e, attempt, retry_wait)
                if hasattr(e, "close"):
                    e.close()
                if attempt < attempts:
                    sleep(wait)
        else:
            raise RunError(f"{stage} batch {i} ({chunk[0]}-{chunk[-1]}) failed after {attempts} attempts: "
                           f"{last!r}; {raw_dir} is incomplete, rerun {resume} {raw_dir} to resume")
    return asked


def fetch(columns_path, p856_raw_dir, raw_dir, batch_sizes=None, spacing=2.0, attempts=5,
          retry_wait=10.0, timeout=90, post=None, sleep=None, now=es.utc_now, log=None, p856_root=None):
    """Ask WDQS the owners of the matched items, then their owners' labels.

    Checks, resume and failure as wikidata_facts.fetch. Owners are never asked for
    their own owners."""
    import time
    post = post or es.http_post
    sleep = sleep or time.sleep
    log = log or sys.stderr
    sizes = dict(BATCH_SIZES, **(batch_sizes or {}))
    bad = {k: v for k, v in sizes.items() if type(v) is not int or v < 1}
    if bad:
        raise RunError(f"batch sizes must be whole numbers of at least 1: {bad}")
    sidecar = wf.columns_sidecar(columns_path)
    if p856_raw_dir is None:
        named = sidecar.get("raw_run") if isinstance(sidecar, dict) else None
        if not isinstance(named, str) or not re.fullmatch(es.RAW_RUN_RE, named):
            raise RunError(f"{es.provenance_path(columns_path)} names no P856 raw run; pass --p856-raw-dir")
        p856_raw_dir = os.path.join(p856_root or os.path.dirname(es.RAW_PREFIX), named)
    if not os.path.isfile(os.path.join(p856_raw_dir, "fetch.json")):
        raise RunError(f"{p856_raw_dir}: no P856 raw run there (no fetch.json); pass --p856-raw-dir")
    if sidecar != es.provenance(p856_raw_dir):
        raise RunError(f"{columns_path} was made from {sidecar.get('raw_run')} (finished "
                       f"{sidecar.get('finished_utc')}), not from {p856_raw_dir}; rerun external_sources.py columns")
    items = wf.distinct_items(wf.read_columns(columns_path))
    os.makedirs(raw_dir, exist_ok=True)
    run_path = os.path.join(raw_dir, "fetch.json")
    want = {"source": SOURCE, "endpoint": es.ENDPOINT, "user_agent": es.USER_AGENT, "queries": QUERIES,
            "batch_sizes": sizes, "columns_file": os.path.basename(columns_path),
            "columns_sha256": es.sha256(columns_path), "p856": sidecar,
            "n_items": len(items), "items_sha256": wf.ids_digest(items)}
    if os.path.exists(run_path):
        run = es.load_json(run_path)
        diff = [k for k in want if run.get(k) != want[k]]
        if diff:
            raise RunError(f"{raw_dir} holds a different run ({', '.join(diff)} differ); use another --raw-dir")
        if run.get("complete"):
            try:
                read_run(raw_dir)
                if all(es.stored_ok(stage_path(raw_dir, s, i), log) for s in STAGES
                       for i in range(run["stages"][s]["n_batches"])):
                    return run
            except RunError:
                pass
            run.update(finished_utc=None, complete=False)
            es.write_run(raw_dir, run)
    else:
        run = dict(want, started_utc=now(), finished_utc=None, complete=False, stages={})
        es.write_run(raw_dir, run)
    asked = 0
    ids = items
    for stage in STAGES:
        if stage == "labels":
            ids = owner_ids(resolve_owners(load_stage(raw_dir, run, "owners"), items, new_stats()))
        entry = {"n_ids": len(ids), "ids_sha256": wf.ids_digest(ids),
                 "n_batches": (len(ids) + sizes[stage] - 1) // sizes[stage]}
        stored = run["stages"].get(stage)
        if stored is not None and stored != entry:
            raise RunError(f"{raw_dir}: the stored {stage} stage was asked for other ids than the stored "
                           f"previous stage gives; use another --raw-dir")
        later = next((s for s in STAGES[STAGES.index(stage) + 1:] if s in run["stages"]), None)
        if stored is None:
            run["stages"][stage] = entry
            es.write_run(raw_dir, run)
        asked = ask_stage(raw_dir, stage, ids, sizes[stage], post, sleep, spacing, attempts, retry_wait,
                          timeout, log, asked, later)
    run.update(finished_utc=now(), complete=True)
    es.write_run(raw_dir, run)
    return run


def checked_names(raw_dir, run, columns_path):
    """The names of columns_path, refused unless it is the file the owners run asked about."""
    if es.sha256(columns_path) != run["columns_sha256"]:
        raise RunError(f"{columns_path} is not the columns file the run in {raw_dir} asked about")
    if wf.columns_sidecar(columns_path) != run["p856"]:
        raise RunError(f"{es.provenance_path(columns_path)} does not match the run in {raw_dir}")
    names = wf.read_columns(columns_path)
    items = wf.distinct_items(names)
    rec = run["stages"]["owners"]
    if (len(items), wf.ids_digest(items)) != (rec.get("n_ids"), rec.get("ids_sha256")):
        raise RunError(f"{raw_dir}: the items of {columns_path} differ from the items the run asked")
    return names, items


def owners_ref(raw_dir, run):
    return {"raw_run": os.path.basename(os.path.normpath(raw_dir)), "finished_utc": run["finished_utc"],
            "fetch_json_sha256": es.sha256(os.path.join(raw_dir, "fetch.json"))}


def parent_ids(raw_dir, run, items):
    """The truthy P749 values of the matched items, before any is dropped."""
    return owner_ids(resolve_owners(load_stage(raw_dir, run, "owners"), items, new_stats(), PARENT_PROPS))


def read_class_run(class_dir):
    """fetch.json of a parent-classes run, checked complete with every batch present."""
    run = es.load_json(os.path.join(class_dir, "fetch.json"))
    if run.get("source") != CLASS_SOURCE:
        raise RunError(f"{class_dir}: not a {CLASS_SOURCE} run")
    if not run.get("complete"):
        raise RunError(f"{class_dir}: fetch.json says the run is not complete; rerun classes-fetch to resume")
    missing = [os.path.basename(stage_path(class_dir, "classes", i)) for i in range(run["stage"]["n_batches"])
               if not os.path.exists(stage_path(class_dir, "classes", i))]
    if missing:
        raise RunError(f"{class_dir}: batch files missing: {missing[:10]}")
    return run


def class_fetch(columns_path, raw_dir, class_dir, batch_size=CLASS_BATCH, spacing=2.0, attempts=5,
                retry_wait=10.0, timeout=90, post=None, sleep=None, now=es.utc_now, log=None):
    """Ask WDQS which P749 parents of the owners run's items are in STATE_CLASSES.

    The owners run must be complete and made from columns_path. A run in class_dir
    asked about anything else is refused; an incomplete one is resumed."""
    import time
    post = post or es.http_post
    sleep = sleep or time.sleep
    log = log or sys.stderr
    if type(batch_size) is not int or batch_size < 1:
        raise RunError(f"the batch size must be a whole number of at least 1: {batch_size!r}")
    owners_run = read_run(raw_dir)
    _, items = checked_names(raw_dir, owners_run, columns_path)
    ids = parent_ids(raw_dir, owners_run, items)
    want = {"source": CLASS_SOURCE, "endpoint": es.ENDPOINT, "user_agent": es.USER_AGENT, "query": CLASS_QUERY,
            "classes": list(STATE_CLASSES), "batch_size": batch_size, "owners": owners_ref(raw_dir, owners_run),
            "stage": {"n_ids": len(ids), "ids_sha256": wf.ids_digest(ids),
                      "n_batches": (len(ids) + batch_size - 1) // batch_size}}
    os.makedirs(class_dir, exist_ok=True)
    run_path = os.path.join(class_dir, "fetch.json")
    if os.path.exists(run_path):
        run = es.load_json(run_path)
        diff = [k for k in want if run.get(k) != want[k]]
        if diff:
            raise RunError(f"{class_dir} holds a different run ({', '.join(diff)} differ); use another --classes-dir")
        if run.get("complete"):
            try:
                read_class_run(class_dir)
                if all(es.stored_ok(stage_path(class_dir, "classes", i), log)
                       for i in range(run["stage"]["n_batches"])):
                    return run
            except RunError:
                pass
            run.update(finished_utc=None, complete=False)
            es.write_run(class_dir, run)
    else:
        run = dict(want, started_utc=now(), finished_utc=None, complete=False)
        es.write_run(class_dir, run)
    ask_stage(class_dir, "classes", ids, batch_size, post, sleep, spacing, attempts, retry_wait, timeout, log,
              0, query=CLASS_QUERY, resume="classes-fetch with --classes-dir")
    run.update(finished_utc=now(), complete=True)
    es.write_run(class_dir, run)
    return run


def state_parents(class_dir, raw_dir, owners_run, ids):
    """The parents among `ids` that the classes run found in STATE_CLASSES. The run
    must have asked about exactly `ids`, from this owners run."""
    run = read_class_run(class_dir)
    if run.get("owners") != owners_ref(raw_dir, owners_run):
        raise RunError(f"{class_dir} was not asked from the owners run in {raw_dir}; rerun classes-fetch")
    if (run["stage"]["n_ids"], run["stage"]["ids_sha256"]) != (len(ids), wf.ids_digest(ids)) \
            or run.get("classes") != list(STATE_CLASSES) or run.get("query") != CLASS_QUERY \
            or run.get("endpoint") != es.ENDPOINT:
        raise RunError(f"{class_dir}: asked about other parents or classes, or with another query or endpoint, "
                       f"than this rule uses; rerun classes-fetch")
    asked, out = set(ids), set()
    for i in range(run["stage"]["n_batches"]):
        path = stage_path(class_dir, "classes", i)
        for b in es.load_batch(path):
            item = wf.item_of(b, path)
            m = wf.ITEM_IRI.match(b.get("class", {}).get("value", ""))
            if item not in asked or not m or m.group(1) not in STATE_CLASSES:
                raise RunError(f"{path}: unexpected binding {b!r}")
            out.add(item)
    return out


def latest_class_dir(raw_dir):
    """The newest complete parent-classes run asked from the owners run in raw_dir;
    else the newest one, which the caller's checks then refuse with a reason."""
    ref = owners_ref(raw_dir, read_run(raw_dir))
    for d in reversed(es.run_dirs(CLASS_PREFIX)):
        try:
            if read_class_run(d).get("owners") == ref:
                return d
        except (RunError, OSError):
            continue
    return es.latest_raw_dir(CLASS_PREFIX)


def manifest(raw_dir, out=None):
    """raw_dir.sha256 for an owners run, a parent-classes run or a PSL copy:
    sha256sum lines, paths relative to the raw dir's parent."""
    run = es.load_json(os.path.join(raw_dir, "fetch.json"))
    if run.get("source") == PSL_SOURCE:
        read_psl_run(raw_dir)
    elif run.get("source") == CLASS_SOURCE:
        read_class_run(raw_dir)
    else:
        read_run(raw_dir)
    raw_dir = os.path.normpath(raw_dir)
    parent = os.path.dirname(raw_dir)
    out = out or raw_dir + ".sha256"
    files = []
    for d, _, fs in os.walk(raw_dir):
        files += [os.path.join(d, f) for f in fs if not f.endswith(".part") and f != ".DS_Store"]
    rel = sorted(os.path.relpath(p, parent) for p in files)
    with open(out, "w", newline="") as f:
        f.writelines(f"{es.sha256(os.path.join(parent, r))}  {r}\n" for r in rel)
    return out, len(rel)


# ---- families --------------------------------------------------------------------

def label_families(labels):
    """[label or ''] per name -> [(family id, size) or None] per name."""
    present = {l for l in labels if l}
    uf = UnionFind()
    for l in sorted(present):
        uf.find(l)
        m = CDN.match(l)
        if m and m.group(1) in present:
            uf.union(m.group(1), l)
    members = {}
    for l in labels:
        if l:
            members.setdefault(uf.find(l), []).append(l)
    out = []
    for l in labels:
        group = members.get(uf.find(l)) if l else None
        if not group or len(group) < 2:
            out.append(None)
        else:
            out.append(("L:" + min(group, key=lambda x: (len(x), x)), len(group)))
    return out


def wd_keys(item_lists, parents):
    """[[qid, ...]] per name and {item: [kept parents]} -> [(basis, key or None)] per
    name, by the rule's steps: one parent; several parents; else one anchor (an item
    that is some name's one parent), no anchor (the lowest-numbered item) or several.
    A name with no item gets ('', None)."""
    keys = []
    for qids in item_lists:
        ps = set().union(*(parents.get(q, []) for q in qids)) if qids else set()
        if not qids:
            keys.append(("", None))
        elif len(ps) == 1:
            keys.append(("parent", next(iter(ps))))
        else:
            keys.append(("several-parents", None) if ps else None)
    anchors = {x[1] for x in keys if x and x[0] == "parent"}
    for i, qids in enumerate(item_lists):
        if keys[i] is None:
            a = sorted({q for q in qids if q in anchors}, key=es.qid_key)
            keys[i] = (("anchor", a[0]) if len(a) == 1 else ("several-anchors", None) if a
                       else ("item", min(qids, key=es.qid_key)))
    return keys


def wd_families(item_lists, parents):
    """[[qid, ...]] per name and {item: [kept parents]} -> [(basis, (family id, size)
    or None)] per name. A family is the names with one key, two or more; keys never chain."""
    keys = wd_keys(item_lists, parents)
    count = collections.Counter(k for _, k in keys if k)
    return [(b, ("W:" + k, count[k]) if k and count[k] >= 2 else None) for b, k in keys]


def provenance(raw_dir, class_dir, psl_dir, run=None):
    """What a families file came from: the owners run (and the P856 run behind its
    columns file), the parent-classes run and the PSL copy."""
    run = run or read_run(raw_dir)
    classes = read_class_run(class_dir)
    psl = read_psl_run(psl_dir)
    return {"source": "owner-families",
            "owners": dict(owners_ref(raw_dir, run), columns_sha256=run["columns_sha256"], p856=run["p856"]),
            "classes": {"raw_run": os.path.basename(os.path.normpath(class_dir)),
                        "finished_utc": classes["finished_utc"],
                        "fetch_json_sha256": es.sha256(os.path.join(class_dir, "fetch.json"))},
            "psl": {"raw_run": os.path.basename(os.path.normpath(psl_dir)),
                    "fetched_utc": psl["fetched_utc"], "sha256": psl["sha256"]}}


def family_columns(raw_dir, class_dir, psl_dir, columns_path):
    """One row per name of the columns file (FAMILY_COLS), plus run statistics."""
    run = read_run(raw_dir)
    names, items = checked_names(raw_dir, run, columns_path)
    stats = new_stats()
    stats["items"] = len(items)
    found = resolve_owners(load_stage(raw_dir, run, "owners"), items, stats, PARENT_PROPS)
    states = state_parents(class_dir, raw_dir, run, owner_ids(found))
    parents = {q: [p for p in ps if p not in states] for q, ps in found.items()}
    stats["items_with_owners"] = sum(1 for v in found.values() if v)
    stats["owners"] = len(owner_ids(found))
    stats["state_parents_dropped"] = len(states)
    stats["items_with_kept_parents"] = sum(1 for v in parents.values() if v)
    psl = load_psl(psl_dir)
    splits = [split_name(domain, psl) for _, domain, _ in names]
    lab = label_families([l for _, l in splits])
    wd = wd_families([qids for _, _, qids in names], parents)
    stats["names_without_label"] = sum(1 for _, l in splits if not l)
    rows = []
    for (rank, domain, qids), (reg, label), lf, (basis, wdf) in zip(names, splits, lab, wd):
        own = sorted(set().union(*(parents.get(q, []) for q in qids)) if qids else set(), key=es.qid_key)
        rows.append([rank, domain, reg, label, lf[0] if lf else "", lf[1] if lf else "",
                     ";".join(qids), ";".join(own), basis, wdf[0] if wdf else "", wdf[1] if wdf else ""])
    stats["names_in_label_families"] = sum(1 for x in lab if x)
    stats["names_in_wd_families"] = sum(1 for _, x in wd if x)
    for b in BASES:
        stats["names_basis_" + b.replace("-", "_")] = sum(1 for x, _ in wd if x == b)
    return rows, stats


def derived_manifest(path):
    """<stem>.sha256 next to the families file: its hash and its sidecar's."""
    out = os.path.splitext(path)[0] + ".sha256"
    files = [path, es.provenance_path(path)]
    with open(out, "w", newline="") as f:
        f.writelines(f"{es.sha256(p)}  {os.path.basename(p)}\n" for p in files)
    return out


def write_families(out, raw_dir, class_dir, psl_dir, columns_path):
    rows, stats = family_columns(raw_dir, class_dir, psl_dir, columns_path)
    es.write_csv(out, FAMILY_COLS, rows)
    prov = dict(provenance(raw_dir, class_dir, psl_dir), stats=stats)
    with open(es.provenance_path(out), "w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(prov, indent=1, sort_keys=True) + "\n")
    derived_manifest(out)
    return rows, stats


# ---- summary ---------------------------------------------------------------------

def read_families(path):
    """The families file and its sidecar, checked: [{col: value}], sidecar."""
    prov_path = es.provenance_path(path)
    try:
        prov = es.load_json(prov_path)
    except FileNotFoundError:
        raise RunError(f"{prov_path} missing: rerun columns") from None
    try:
        with open(path, newline="", encoding="utf-8") as f:
            r = csv.reader(f)
            header = next(r, None)
            if header != FAMILY_COLS:
                raise RunError(f"{path}: header is {header}, expected {FAMILY_COLS}")
            rows = []
            for lineno, row in enumerate(r, 2):
                if len(row) != len(FAMILY_COLS):
                    raise RunError(f"{path}:{lineno}: expected {len(FAMILY_COLS)} fields")
                rows.append(dict(zip(FAMILY_COLS, row)))
    except (UnicodeDecodeError, csv.Error) as e:
        raise RunError(f"{path}: unreadable families file ({e})") from None
    return rows, prov


def read_refused(path, domains):
    """data/derived/domaininfo-names.csv -> {name: refused}, for exactly `domains`."""
    out = {}
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                v = row.get("can_fetch")
                if v not in ("true", "false"):
                    raise RunError(f"{path}: can_fetch {v!r} for {row.get('name')!r}")
                out[row["name"]] = v == "false"
    except (UnicodeDecodeError, KeyError, csv.Error) as e:
        raise RunError(f"{path}: unreadable names file ({e!r})") from None
    if set(out) != set(domains):
        raise RunError(f"{path}: its names are not the families file's names")
    return out


def groups(rows, view, large):
    """Families of a view as lists of domains, size 2 or more; with large='dissolved'
    the families above LARGE names are dropped (a combined family is built from the
    kept label and Wikidata families and dropped too when still above LARGE)."""
    def by(col):
        g = {}
        for r in rows:
            if r[col]:
                g.setdefault(r[col], []).append(r["domain"])
        return [m for m in g.values() if len(m) >= 2 and (large == "kept" or len(m) <= LARGE)]
    if view == "label":
        out = by("family_label")
    elif view == "wikidata":
        out = by("family_wd")
    else:
        uf = UnionFind()
        for m in by("family_label") + by("family_wd"):
            for d in m[1:]:
                uf.union(m[0], d)
        g = {}
        for r in rows:
            if r["domain"] in uf.parent:
                g.setdefault(uf.find(r["domain"]), []).append(r["domain"])
        out = [m for m in g.values() if len(m) >= 2 and (large == "kept" or len(m) <= LARGE)]
    return out


def share(n, d):
    return f"{n / d:.4f}" if d else ""


def read_checked_families(families_path, raw_dir, class_dir, psl_dir):
    """read_families, refusing a file not made from raw_dir, class_dir and psl_dir."""
    rows, prov = read_families(families_path)
    want = provenance(raw_dir, class_dir, psl_dir)
    if not isinstance(prov, dict) or {k: v for k, v in prov.items() if k != "stats"} != want:
        raise RunError(f"{families_path} was not made from {raw_dir}, {class_dir} and {psl_dir}; rerun columns")
    return rows, prov


def summary(families_path, names_path, raw_dir, class_dir, psl_dir):
    """Rows of study/owner-families.csv. The families file must come from the three runs."""
    rows, prov = read_checked_families(families_path, raw_dir, class_dir, psl_dir)
    refused = read_refused(names_path, [r["domain"] for r in rows])
    n, n_ref = len(rows), sum(refused.values())
    out = []
    for view in VIEWS:
        all_groups = groups(rows, view, "kept")
        big = [m for m in all_groups if len(m) > LARGE]
        for large in ("kept", "dissolved"):
            fam = all_groups if large == "kept" else groups(rows, view, "dissolved")
            in_fam = sum(len(m) for m in fam)
            ref = [sum(refused[d] for d in m) for m in fam]
            single_ref = n_ref - sum(ref)
            units = len(fam) + n - in_fam
            any_ = sum(1 for k in ref if k)
            all_ = sum(1 for k, m in zip(ref, fam) if k == len(m))
            mean = sum(k / len(m) for k, m in zip(ref, fam)) + single_ref
            out.append([prov["owners"]["raw_run"], prov["classes"]["raw_run"], prov["psl"]["raw_run"], view, large, n, n_ref, share(n_ref, n),
                        len(fam), in_fam, sum(ref), any_, all_, any_ - all_, len(big), sum(len(m) for m in big),
                        units, any_ + single_ref, share(any_ + single_ref, units), all_ + single_ref,
                        share(all_ + single_ref, units), share(mean, units)])
    return out


# ---- hand-look listing -----------------------------------------------------------

def listing(families_path, names_path, raw_dir, class_dir, psl_dir, facts_path=None, top=50):
    """Markdown: the `top` largest families of both columns, then every split family.
    The families file must come from the three runs."""
    rows, _ = read_checked_families(families_path, raw_dir, class_dir, psl_dir)
    refused = read_refused(names_path, [r["domain"] for r in rows])
    run = read_run(raw_dir)
    found = {}
    for b in load_stage(raw_dir, run, "labels"):
        if "label" in b:
            found.setdefault(wf.item_of(b, "labels"), {}).setdefault(b["label"].get("xml:lang"), set()).add(
                b["label"]["value"])
    labels = {q: min(v.get("en") or v.get("mul")) for q, v in found.items() if v.get("en") or v.get("mul")}
    if facts_path:
        with open(facts_path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                for q, l in zip(r["wd_qids"].split(";"), r["wd_label"].split(";")):
                    if q and l:
                        labels.setdefault(q, l)
    fams = []
    for col, kind in (("family_label", "label"), ("family_wd", "wikidata")):
        g = {}
        for r in rows:
            if r[col]:
                g.setdefault(r[col], []).append(r)
        for fid, members in g.items():
            k = sum(refused[r["domain"]] for r in members)
            fams.append((kind, fid, members, k))
    fams.sort(key=lambda f: (-len(f[2]), f[0], f[1]))

    def name_of(fid):
        q = fid[2:]
        return f"{fid} ({labels[q]})" if fid.startswith("W:") and q in labels else fid

    def names_cell(members, limit):
        shown = [r["domain"] + ("*" if refused[r["domain"]] else "") for r in members[:limit]]
        return ", ".join(shown) + (f", ... (+{len(members) - limit})" if len(members) > limit else "")

    lines = [f"Largest {top} families (both columns; `*` marks a refused name, first 12 names by rank)", "",
             "| # | column | family | names | refused | names (by rank) |", "|---|---|---|---|---|---|"]
    for i, (kind, fid, members, k) in enumerate(fams[:top], 1):
        lines.append(f"| {i} | {kind} | {name_of(fid)} | {len(members)} | {k} | {names_cell(members, 12)} |")
    lines += ["", "Split families (some names refused, some not)", "",
              "| column | family | names | refused | names (by rank) |", "|---|---|---|---|---|"]
    for kind, fid, members, k in sorted(fams, key=lambda f: (f[0], -f[3], -len(f[2]), f[1])):
        if 0 < k < len(members):
            lines.append(f"| {kind} | {name_of(fid)} | {len(members)} | {k} | {names_cell(members, 30)} |")
    return "\n".join(lines) + "\n"


# ---- command line ----------------------------------------------------------------

def cmd_psl_fetch(a):
    psl_dir = a.raw_dir or es.default_fetch_dir(PSL_PREFIX)
    run = psl_fetch(psl_dir)
    print(f"{psl_dir}: {run['bytes']} bytes, sha256 {run['sha256']} (fetched {run['fetched_utc']})")


def cmd_fetch(a):
    raw_dir = a.raw_dir or es.default_fetch_dir(RAW_PREFIX)
    run = fetch(a.columns, a.p856_raw_dir, raw_dir,
                batch_sizes={"owners": a.owners_batch, "labels": a.labels_batch},
                spacing=a.spacing, attempts=a.attempts, retry_wait=a.retry_wait, timeout=a.timeout)
    print(f"{raw_dir}: " + ", ".join(f"{s} {run['stages'][s]['n_batches']} batches" for s in STAGES)
          + f", complete (finished {run['finished_utc']})")


def cmd_classes_fetch(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    class_dir = a.classes_dir or es.default_fetch_dir(CLASS_PREFIX)
    run = class_fetch(a.columns, raw_dir, class_dir, batch_size=a.batch, spacing=a.spacing, attempts=a.attempts,
                      retry_wait=a.retry_wait, timeout=a.timeout)
    print(f"{class_dir}: {run['stage']['n_ids']} parents in {run['stage']['n_batches']} batches, "
          f"complete (finished {run['finished_utc']})")


def cmd_manifest(a):
    out, n = manifest(a.raw_dir, a.out)
    print(f"wrote {out}: {n} files")


def cmd_columns(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    class_dir = a.classes_dir or latest_class_dir(raw_dir)
    psl_dir = a.psl_dir or es.latest_raw_dir(PSL_PREFIX)
    rows, stats = write_families(a.out, raw_dir, class_dir, psl_dir, a.columns)
    print(f"wrote {a.out}: {len(rows)} rows from {raw_dir}, {class_dir} and {psl_dir}; "
          + ", ".join(f"{k} {v}" for k, v in stats.items()))


def cmd_summary(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    class_dir = a.classes_dir or latest_class_dir(raw_dir)
    psl_dir = a.psl_dir or es.latest_raw_dir(PSL_PREFIX)
    rows = summary(a.families, a.names, raw_dir, class_dir, psl_dir)
    es.write_csv(a.out, SUMMARY_COLS, rows)
    print(f"wrote {a.out}: {len(rows)} rows")


def cmd_families(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    class_dir = a.classes_dir or latest_class_dir(raw_dir)
    psl_dir = a.psl_dir or es.latest_raw_dir(PSL_PREFIX)
    text = listing(a.families, a.names, raw_dir, class_dir, psl_dir, a.facts, a.top)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print(f"wrote {a.out}")


def parser():
    import argparse
    p = argparse.ArgumentParser(prog="owner_families.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    raw_help = "default: the latest data/raw/wikidata-owners-YYYYMMDD/"
    psl_help = "default: the latest data/raw/psl-YYYYMMDD/"
    class_help = "default: the latest complete data/raw/wikidata-owner-classes-YYYYMMDD/ asked from --raw-dir"
    c = sub.add_parser("psl-fetch", help="NETWORK: download the Public Suffix List once")
    c.add_argument("--raw-dir", help="default: data/raw/psl-<today UTC>/")
    c.set_defaults(func=cmd_psl_fetch)
    c = sub.add_parser("fetch", help="NETWORK: ask WDQS the owners of the matched items")
    c.add_argument("--columns", default=es.COLUMNS_OUT, help="its .json sidecar must match --p856-raw-dir")
    c.add_argument("--p856-raw-dir", help="default: the data/raw/ run the columns sidecar names (raw_run)")
    c.add_argument("--raw-dir", help="default: the latest incomplete data/raw/wikidata-owners-YYYYMMDD/, "
                                     "else data/raw/wikidata-owners-<today UTC>/")
    c.add_argument("--owners-batch", type=int, default=BATCH_SIZES["owners"])
    c.add_argument("--labels-batch", type=int, default=BATCH_SIZES["labels"])
    c.add_argument("--spacing", type=float, default=2.0, help="seconds between requests")
    c.add_argument("--attempts", type=int, default=5, help="tries per batch before the run stops")
    c.add_argument("--retry-wait", type=float, default=10.0,
                   help="seconds before the first retry, doubling after (max %d s)" % es.MAX_WAIT)
    c.add_argument("--timeout", type=float, default=90.0)
    c.set_defaults(func=cmd_fetch)
    c = sub.add_parser("classes-fetch", help="NETWORK: ask WDQS which P749 parents are states")
    c.add_argument("--columns", default=es.COLUMNS_OUT, help="the columns file the owners run asked about")
    c.add_argument("--raw-dir", help="the owners run; " + raw_help)
    c.add_argument("--classes-dir", help="default: the latest incomplete data/raw/wikidata-owner-classes-YYYYMMDD/, "
                                         "else data/raw/wikidata-owner-classes-<today UTC>/")
    c.add_argument("--batch", type=int, default=CLASS_BATCH)
    c.add_argument("--spacing", type=float, default=2.0, help="seconds between requests")
    c.add_argument("--attempts", type=int, default=5, help="tries per batch before the run stops")
    c.add_argument("--retry-wait", type=float, default=10.0,
                   help="seconds before the first retry, doubling after (max %d s)" % es.MAX_WAIT)
    c.add_argument("--timeout", type=float, default=90.0)
    c.set_defaults(func=cmd_classes_fetch)
    c = sub.add_parser("manifest", help="owners run, parent-classes run or PSL copy -> <raw-dir>.sha256")
    c.add_argument("--raw-dir", required=True)
    c.add_argument("--out", help="default: <raw-dir>.sha256")
    c.set_defaults(func=cmd_manifest)
    c = sub.add_parser("columns", help="owners run + PSL -> one row per name")
    c.add_argument("--raw-dir", help=raw_help)
    c.add_argument("--psl-dir", help=psl_help)
    c.add_argument("--columns", default=es.COLUMNS_OUT, help="the columns file the run asked about")
    c.add_argument("--classes-dir", help=class_help)
    c.add_argument("--out", default=FAMILIES_OUT, help="its .json sidecar and .sha256 manifest go next to it")
    c.set_defaults(func=cmd_columns)
    c = sub.add_parser("summary", help="families file + can_fetch -> the summary table")
    c.add_argument("--families", default=FAMILIES_OUT)
    c.add_argument("--names", default=NAMES, help="domaininfo-names.csv (can_fetch)")
    c.add_argument("--raw-dir", help="the run the families came from; " + raw_help)
    c.add_argument("--classes-dir", help=class_help)
    c.add_argument("--psl-dir", help="the PSL copy the families came from; " + psl_help)
    c.add_argument("--out", default=SUMMARY_OUT)
    c.set_defaults(func=cmd_summary)
    c = sub.add_parser("families", help="Markdown listing for the hand look")
    c.add_argument("--out", required=True)
    c.add_argument("--families", default=FAMILIES_OUT)
    c.add_argument("--names", default=NAMES)
    c.add_argument("--raw-dir", help=raw_help)
    c.add_argument("--psl-dir", help="the PSL copy the families came from; " + psl_help)
    c.add_argument("--facts", help="wikidata-facts.csv, for item labels; without it, families keyed by an item show a bare QID")
    c.add_argument("--classes-dir", help=class_help)
    c.add_argument("--top", type=int, default=50)
    c.set_defaults(func=cmd_families)
    return p


def main(argv):
    a = parser().parse_args(argv)
    try:
        a.func(a)
    except RunError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
