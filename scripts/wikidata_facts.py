"""Wikidata item facts for the names the P856 run matched.

The rule is study/external-sources.md, "Wikidata item facts"; this file applies it.
Helpers (retry, atomic writes, run record, Tranco bands) come from external_sources.

Usage (stdlib only, run with python3 -I; every path has a repo-relative default):
  python3 -I scripts/wikidata_facts.py fetch [--raw-dir data/raw/wikidata-facts-YYYYMMDD]
      NETWORK. Reads data/derived/wikidata-columns.csv (its .json sidecar must
      match the P856 raw run, --p856-raw-dir, default the run it names), then asks WDQS
      in three stages, 2 s apart: item statements (items-NNNNN.json, 100 items),
      P159 location -> P17 (hop-NNNNN.json, 100), en/mul labels and en
      descriptions (labels-NNNNN.json, 200), plus fetch.json (the run record).
      Resumes like external_sources.py fetch; a batch failing all its attempts
      stops the run with a non-zero exit. A complete run is left untouched.
  python3 -I scripts/wikidata_facts.py manifest [--raw-dir ...]
      -> data/raw/wikidata-facts-YYYYMMDD.sha256 (sha256sum format)
  python3 -I scripts/wikidata_facts.py columns [--raw-dir ...] [--columns ...] [--out ...]
      -> data/derived/wikidata-facts.csv, one row per name of the columns file,
         and data/derived/wikidata-facts.json, the runs it came from
  python3 -I scripts/wikidata_facts.py fill [--facts ...] [--raw-dir ...] [--out ...]
      -> study/wikidata-fill.csv, fill rate per rank band and property
--raw-dir defaults to the latest data/raw/wikidata-facts-YYYYMMDD/ (fetch: the
latest incomplete run, else today, UTC).
"""
import csv, json, os, re, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I leaves it off
import external_sources as es  # noqa: E402

RunError = es.RunError
ROOT = es.ROOT
RAW_PREFIX = os.path.join(ROOT, "data/raw/wikidata-facts-")
FACTS_OUT = os.path.join(ROOT, "data/derived/wikidata-facts.csv")
FILL_OUT = os.path.join(ROOT, "study/wikidata-fill.csv")
SOURCE = "wikidata-facts"
PROPS = ("P31", "P17", "P495", "P159", "P407", "P452", "P571")
QID_PROPS = PROPS[:-1]  # item-valued; P571 is a time
STAGES = ("items", "hop", "labels")
WIKIBASE = "http://wikiba.se/ontology#"
PREFERRED, NORMAL, DEPRECATED = (WIKIBASE + r for r in ("PreferredRank", "NormalRank", "DeprecatedRank"))
ITEM_IRI = re.compile(r"^http://www\.wikidata\.org/entity/(Q[1-9][0-9]*)$")
QID = re.compile(r"^Q[1-9][0-9]*$")
TIME = re.compile(r"^([+-]?)([0-9]+)-[0-9]{2}-[0-9]{2}T")
YEAR_PRECISION = 9  # 9 year, 10 month, 11 day; 8 decade, 7 century, 6 millennium
FACT_COLS = ["rank", "domain", "wd_qids", "wd_label", "wd_description",
             "wd_p31", "wd_p31_label", "wd_p17", "wd_p17_label", "wd_p495", "wd_p495_label",
             "wd_p159", "wd_p159_label", "wd_p159_country", "wd_p159_country_label",
             "wd_p407", "wd_p407_label", "wd_p452", "wd_p452_label", "wd_p571"]
FILL_PROPS = ["label", "description", "p31", "p17", "p495", "p159", "p159_country", "p407", "p452", "p571"]
FILL_COLS = ["source_version", "p856_run", "run_date", "band", "property", "names_matched",
             "names_filled", "share"]

PREFIXES = """PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX p: <http://www.wikidata.org/prop/>
PREFIX ps: <http://www.wikidata.org/prop/statement/>
PREFIX psv: <http://www.wikidata.org/prop/statement/value/>
PREFIX wikibase: <http://wikiba.se/ontology#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX schema: <http://schema.org/>
"""


def statements_query(props):
    """Every statement of `props` with its rank, value and (P571) precision, and the
    item's redirect target; one %s for the VALUES list."""
    blocks = ["{ ?item owl:sameAs ?to }"]
    for p in props:
        prec = f" OPTIONAL {{ ?st psv:{p}/wikibase:timePrecision ?prec }}" if p == "P571" else ""
        blocks.append(f'{{ ?item p:{p} ?st . ?st wikibase:rank ?rank . OPTIONAL {{ ?st ps:{p} ?v }}{prec}'
                      f' BIND("{p}" AS ?prop) }}')
    return (PREFIXES + "SELECT ?item ?to ?prop ?rank ?v ?prec WHERE {\n  VALUES ?item { %s }\n  "
            + "\n  UNION ".join(blocks) + "\n}")


QUERIES = {
    "items": statements_query(PROPS),
    "hop": statements_query(("P17",)),
    "labels": PREFIXES + """SELECT ?item ?label ?desc WHERE {
  VALUES ?item { %s }
  { ?item rdfs:label ?label . FILTER(LANG(?label) = "en" || LANG(?label) = "mul") }
  UNION { ?item schema:description ?desc . FILTER(LANG(?desc) = "en") }
}""",
}
BATCH_SIZES = {"items": 100, "hop": 100, "labels": 200}


def stage_path(raw_dir, stage, i):
    return os.path.join(raw_dir, f"{stage}-{i:05d}.json")


def ids_digest(ids):
    import hashlib
    return hashlib.sha256("".join(q + "\n" for q in ids).encode("ascii")).hexdigest()


# ---- reading the columns file -------------------------------------------------

def read_columns(columns_path):
    """[(rank, domain, [qid, ...])] from a wikidata-columns.csv, checked. Only `root`
    rows give items: a name whose best kind is path or subdomain gets [] (the rule's
    "Wikidata item facts", Input)."""
    try:
        with open(columns_path, newline="", encoding="utf-8") as f, es.big_cells():
            r = csv.reader(f)
            header = next(r, None)
            if header != es.WD_COLS:
                raise RunError(f"{columns_path}: header is {header}, expected {es.WD_COLS}")
            rows = []
            for lineno, row in enumerate(r, 2):
                if len(row) != len(es.WD_COLS):
                    raise RunError(f"{columns_path}:{lineno}: expected {len(es.WD_COLS)} fields")
                if row[2] not in ("",) + es.KINDS:
                    raise RunError(f"{columns_path}:{lineno}: unknown match kind {row[2]!r}")
                qids = row[3].split(";") if row[3] else []
                bad = [q for q in qids if not QID.match(q)]
                if bad:
                    raise RunError(f"{columns_path}:{lineno}: not a QID: {bad[0]!r}")
                rows.append((int(row[0]), row[1], qids if row[2] == "root" else []))
    except (UnicodeDecodeError, ValueError, csv.Error) as e:
        raise RunError(f"{columns_path}: unreadable columns file ({e})") from None
    return rows


def columns_sidecar(columns_path):
    prov_path = es.provenance_path(columns_path)
    try:
        return es.load_json(prov_path)
    except FileNotFoundError:
        raise RunError(f"{prov_path} missing: rerun external_sources.py columns") from None


def distinct_items(rows):
    return sorted({q for _, _, qids in rows for q in qids}, key=es.qid_key)


# ---- parsing stored responses -----------------------------------------------

def item_of(b, where):
    m = ITEM_IRI.match(b.get("item", {}).get("value", ""))
    if not m:
        raise RunError(f"{where}: binding without an item IRI: {b!r}")
    return m.group(1)


def parse_statements(bindings, where):
    """Bindings of a statements_query -> {item: {"to": qid or None, "props": {P: [(rank, value)]}}}.

    value is a QID, (time string, precision or None) for P571, or None for a
    somevalue/novalue snak (or any value that is not a Wikidata item or time)."""
    out = {}
    for b in bindings:
        item = item_of(b, where)
        rec = out.setdefault(item, {"to": None, "props": {}})
        if "to" in b:
            m = ITEM_IRI.match(b["to"].get("value", ""))
            rec["to"] = m.group(1) if m else b["to"].get("value", "")
            continue
        prop = b.get("prop", {}).get("value")
        rank = b.get("rank", {}).get("value")
        if prop not in PROPS or rank not in (PREFERRED, NORMAL, DEPRECATED):
            raise RunError(f"{where}: unexpected binding (property {prop!r}, rank {rank!r})")
        v = b.get("v")
        if v is None:
            value = None  # novalue
        elif prop == "P571":
            if v.get("type") == "literal" and TIME.match(v.get("value", "")):
                prec = b.get("prec", {}).get("value")
                value = (v["value"], int(prec) if prec is not None else None)
            else:
                value = None  # somevalue
        else:
            m = ITEM_IRI.match(v.get("value", "")) if v.get("type") == "uri" else None
            value = m.group(1) if m else None  # somevalue (blank node or genid)
        rec["props"].setdefault(prop, []).append((rank, value))
    return out


def truthy(statements, stats):
    """[(rank, value)] of one item and property -> the values wdt: gives: deprecated
    dropped; preferred, if any, else normal; then value snaks only."""
    best = PREFERRED if any(r == PREFERRED for r, _ in statements) else NORMAL
    kept = []
    for r, v in statements:
        if r == DEPRECATED:
            stats["deprecated_dropped"] += 1
        elif r != best:
            stats["hidden_by_preferred"] += 1
        elif v is None:
            stats["non_value_snaks"] += 1
        else:
            kept.append(v)
    return kept


def year_of(value, stats):
    """(ps:P571 xsd:dateTime string, precision) -> signed year string, or None when
    coarser than a year. The RDF literal numbers years as XSD 1.1 does (0000 is 1 BCE,
    -0500 is 501 BCE); the result is the historical year, with no year 0 (-1, -501)."""
    t, prec = value
    if prec is None or prec < YEAR_PRECISION:
        stats["p571_imprecise"] += 1
        return None
    sign, digits = TIME.match(t).groups()
    year = int(sign + digits)
    return str(year - 1 if year <= 0 else year)


def load_stage(raw_dir, run, stage):
    bindings = []
    for i in range(run["stages"][stage]["n_batches"]):
        bindings += es.load_batch(stage_path(raw_dir, stage, i))
    return bindings


def resolve_items(bindings, items, stats):
    """Stage-1 bindings -> {item: {P: [values]}} (truthy; P571 as years), the set of
    redirected items, and the set of items with no row at all (no facts)."""
    parsed = parse_statements(bindings, "items stage")
    facts, redirected, bare = {}, set(), set()
    for item in items:
        rec = parsed.get(item)
        if rec is None:
            bare.add(item)
            facts[item] = {}  # no facts, but its label is still asked
            continue
        if rec["to"] is not None:
            redirected.add(item)
            continue
        props = {}
        for p, sts in rec["props"].items():
            vals = truthy(sts, stats)
            if p == "P571":
                years = {y for y in (year_of(v, stats) for v in vals) if y is not None}
                props[p] = sorted(years, key=int)
            else:
                props[p] = sorted(set(vals), key=es.qid_key)
        facts[item] = props
    stats["items_redirected"] = len(redirected)
    return facts, redirected, bare


def hop_ids(facts):
    return sorted({loc for props in facts.values() for loc in props.get("P159", [])}, key=es.qid_key)


def resolve_hop(bindings, locations, stats):
    """Stage-2 bindings -> {location: [truthy P17 QIDs]}."""
    parsed = parse_statements(bindings, "hop stage")
    out = {}
    for loc in locations:
        rec = parsed.get(loc)
        if rec is not None and rec["to"] is not None:
            stats["locations_redirected"] += 1
            continue
        countries = truthy(rec["props"].get("P17", []), stats) if rec else []
        if not countries:
            stats["locations_without_p17"] += 1
        out[loc] = sorted(set(countries), key=es.qid_key)
    return out


def hq_countries(props, loc_country):
    return sorted({c for loc in props.get("P159", []) for c in loc_country.get(loc, [])}, key=es.qid_key)


def label_ids(facts, loc_country):
    ids = set(facts)
    for props in facts.values():
        for p in QID_PROPS:
            ids.update(props.get(p, []))
        ids.update(hq_countries(props, loc_country))
    return sorted(ids, key=es.qid_key)


def sanitise(text):
    return text.replace(";", ",").replace("|", "/")


def resolve_labels(bindings, ids, stats):
    """Stage-3 bindings -> ({id: label}, {id: description}): label en, else mul, else
    none; description en only; ';' and '|' replaced (and counted)."""
    found = {}
    for b in bindings:
        q = item_of(b, "labels stage")
        for var in ("label", "desc"):
            if var in b:
                lang = b[var].get("xml:lang")
                found.setdefault((q, var, lang), set()).add(b[var].get("value", ""))
    labels, descs = {}, {}
    for q in ids:
        for target, var, langs in ((labels, "label", ("en", "mul")), (descs, "desc", ("en",))):
            for lang in langs:
                vals = found.get((q, var, lang))
                if vals:
                    text = min(vals)
                    if var == "label" and lang == "mul":
                        stats["labels_from_mul"] += 1
                    clean = sanitise(text)
                    if clean != text:
                        stats["sanitised"] += 1
                    target[q] = clean
                    break
        if q not in labels:
            stats["ids_without_label"] += 1
    return labels, descs


# ---- fetch -------------------------------------------------------------------

def read_run(raw_dir):
    """fetch.json, checked complete with every stage file present."""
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


def provenance(raw_dir, run=None):
    """What a facts file came from: this run, and the P856 run behind its columns."""
    run = run or read_run(raw_dir)
    return {"source": SOURCE, "raw_run": os.path.basename(os.path.normpath(raw_dir)),
            "finished_utc": run["finished_utc"],
            "fetch_json_sha256": es.sha256(os.path.join(raw_dir, "fetch.json")),
            "columns_sha256": run["columns_sha256"], "p856": run["p856"]}


def ask_stage(raw_dir, stage, ids, batch_size, post, sleep, spacing, attempts, retry_wait,
              timeout, log, asked, later=None):
    """Store each batch of `ids` as raw_dir/<stage>-NNNNN.json; batches already stored
    are not asked again. Once a later stage has started (`later`), a missing or
    unusable batch is refused, not asked: the later stage was built from it.
    Returns the running request count."""
    headers = {"User-Agent": es.USER_AGENT, "Accept": "application/sparql-results+json",
               "Content-Type": "application/x-www-form-urlencoded"}
    n_batches = (len(ids) + batch_size - 1) // batch_size
    for i in range(n_batches):
        path = stage_path(raw_dir, stage, i)
        if es.stored_ok(path, log):
            continue
        if later:
            raise RunError(f"{stage} batch {i} is missing or unusable, but the {later} stage was already "
                           f"built from it; start a new run with another --raw-dir")
        chunk = ids[i * batch_size:(i + 1) * batch_size]
        query = QUERIES[stage] % " ".join("wd:" + q for q in chunk)
        data = urllib.parse.urlencode({"query": query}).encode()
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
                           f"{last!r}; {raw_dir} is incomplete, rerun fetch with --raw-dir {raw_dir} to resume")
    return asked


def fetch(columns_path, p856_raw_dir, raw_dir, batch_sizes=None, spacing=2.0, attempts=5,
          retry_wait=10.0, timeout=90, post=None, sleep=None, now=es.utc_now, log=None, p856_root=None):
    """Ask WDQS stage by stage; each stage's ids come from the stored previous stage.

    The columns file's sidecar must equal the record of the P856 run: p856_raw_dir,
    or (None) the run the sidecar names, under p856_root (default data/raw/). A batch
    that fails `attempts` times raises RunError naming it and leaves the run
    incomplete; a rerun resumes. A run already complete is left byte for byte as it is."""
    import time
    post = post or es.http_post
    sleep = sleep or time.sleep
    log = log or sys.stderr
    sizes = dict(BATCH_SIZES, **(batch_sizes or {}))
    bad = {k: v for k, v in sizes.items() if type(v) is not int or v < 1}
    if bad:
        raise RunError(f"batch sizes must be whole numbers of at least 1: {bad}")
    sidecar = columns_sidecar(columns_path)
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
    items = distinct_items(read_columns(columns_path))
    os.makedirs(raw_dir, exist_ok=True)
    run_path = os.path.join(raw_dir, "fetch.json")
    want = {"source": SOURCE, "endpoint": es.ENDPOINT, "user_agent": es.USER_AGENT, "queries": QUERIES,
            "batch_sizes": sizes, "columns_file": os.path.basename(columns_path),
            "columns_sha256": es.sha256(columns_path), "p856": sidecar,
            "n_items": len(items), "items_sha256": ids_digest(items)}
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
                    return run  # nothing to do: fetch.json and its hash stay as they are
            except RunError:
                pass
            # a stored file of a complete run is unusable: incomplete until repaired
            run.update(finished_utc=None, complete=False)
            es.write_run(raw_dir, run)
    else:
        run = dict(want, started_utc=now(), finished_utc=None, complete=False, stages={})
        es.write_run(raw_dir, run)
    stats = new_stats()
    asked = 0
    ids = items
    for stage in STAGES:
        if stage == "hop":
            facts, _, _ = resolve_items(load_stage(raw_dir, run, "items"), items, stats)
            ids = hop_ids(facts)
        elif stage == "labels":
            loc_country = resolve_hop(load_stage(raw_dir, run, "hop"), ids, stats)
            ids = label_ids(facts, loc_country)
        entry = {"n_ids": len(ids), "ids_sha256": ids_digest(ids),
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
        f.writelines(f"{es.sha256(os.path.join(parent, r))}  {r}\n" for r in rel)
    return out, len(rel)


# ---- columns and fill ----------------------------------------------------------

def new_stats():
    return dict.fromkeys(["items", "items_redirected", "items_missing", "items_without_statements",
                          "deprecated_dropped",
                          "hidden_by_preferred", "non_value_snaks", "p571_imprecise", "locations",
                          "locations_redirected", "locations_without_p17", "labels_from_mul",
                          "ids_without_label", "sanitised"], 0)


def facts_columns(raw_dir, columns_path):
    """One row per name of the columns file (FACT_COLS), plus run statistics."""
    run = read_run(raw_dir)
    if es.sha256(columns_path) != run["columns_sha256"]:
        raise RunError(f"{columns_path} is not the columns file the run in {raw_dir} asked about")
    if columns_sidecar(columns_path) != run["p856"]:
        raise RunError(f"{es.provenance_path(columns_path)} does not match the run in {raw_dir}")
    names = read_columns(columns_path)

    def asked(stage, ids):  # the ids derived now must be the ids the run asked
        rec = run["stages"][stage]
        if (len(ids), ids_digest(ids)) != (rec.get("n_ids"), rec.get("ids_sha256")):
            raise RunError(f"{raw_dir}: the {stage} ids derived now differ from the ids the run asked "
                           f"({len(ids)} vs {rec.get('n_ids')}); refetch into a new --raw-dir")
        return ids

    items = asked("items", distinct_items(names))
    stats = new_stats()
    stats["items"] = len(items)
    facts, redirected, bare = resolve_items(load_stage(raw_dir, run, "items"), items, stats)
    locs = asked("hop", hop_ids(facts))
    stats["locations"] = len(locs)
    loc_country = resolve_hop(load_stage(raw_dir, run, "hop"), locs, stats)
    ids = asked("labels", label_ids(facts, loc_country))
    labels, descs = resolve_labels(load_stage(raw_dir, run, "labels"), ids, stats)
    for q in bare:  # no statement row: missing (deleted) if it has no label or description either
        stats["items_without_statements" if q in labels or q in descs else "items_missing"] += 1

    def item_cells(q):
        props = facts.get(q, {})  # a redirected or empty item: every slot empty
        vals = {p: props.get(p, []) for p in PROPS}
        vals["P159c"] = hq_countries(props, loc_country)
        cells = [labels.get(q, "") if q in facts else "", descs.get(q, "") if q in facts else ""]
        for p in ("P31", "P17", "P495", "P159", "P159c", "P407", "P452"):
            cells += ["|".join(vals[p]), "|".join(labels.get(v, "") for v in vals[p])]
        cells.append("|".join(vals["P571"]))
        return cells

    cache = {}
    rows = []
    for rank, domain, qids in names:
        if not qids:
            rows.append([rank, domain, ""] + [""] * (len(FACT_COLS) - 3))
            continue
        for q in qids:
            if q not in cache:
                cache[q] = item_cells(q)
        rows.append([rank, domain, ";".join(qids)] + [";".join(c) for c in zip(*(cache[q] for q in qids))])
    return rows, stats


def write_provenance(facts_path, raw_dir, stats=None):
    """The facts file's .json sidecar: provenance(raw_dir), plus the columns run's stats."""
    prov = provenance(raw_dir)
    if stats is not None:
        prov["stats"] = stats
    with open(es.provenance_path(facts_path), "w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(prov, indent=1, sort_keys=True) + "\n")


def fill(facts_path, raw_dir):
    """Rows of study/wikidata-fill.csv: every band, then 'all', times FILL_PROPS.

    Version and date come from the stored run, never the clock. The facts file must
    have been made from that same run (its .json sidecar)."""
    prov_path = es.provenance_path(facts_path)
    try:
        prov = es.load_json(prov_path)
    except FileNotFoundError:
        raise RunError(f"{prov_path} missing: rerun columns, which records the raw run") from None
    run = read_run(raw_dir)
    if not isinstance(prov, dict) or {k: v for k, v in prov.items() if k != "stats"} != provenance(raw_dir, run):
        prov = prov if isinstance(prov, dict) else {}
        raise RunError(f"{facts_path} was made from {prov.get('raw_run')} "
                       f"(finished {prov.get('finished_utc')}), not from {raw_dir}; rerun columns")
    col = {c: i for i, c in enumerate(FACT_COLS)}
    names = []
    try:
        with open(facts_path, newline="", encoding="utf-8") as f, es.big_cells():
            r = csv.reader(f)
            header = next(r, None)
            if header != FACT_COLS:
                raise RunError(f"{facts_path}: header is {header}, expected {FACT_COLS}")
            for lineno, row in enumerate(r, 2):
                if len(row) != len(FACT_COLS):
                    raise RunError(f"{facts_path}:{lineno}: expected {len(FACT_COLS)} fields, got {len(row)}")
                filled = {p: any(row[col["wd_" + p]].split(";")) for p in FILL_PROPS}
                names.append((int(row[0]), bool(row[col["wd_qids"]]), filled))
    except (UnicodeDecodeError, ValueError, csv.Error) as e:
        raise RunError(f"{facts_path}: unreadable facts file ({e})") from None
    version = os.path.basename(os.path.normpath(raw_dir))
    out = []
    for band, lo, hi in es.BANDS + [("all", 1, float("inf"))]:
        matched = [f for rank, m, f in names if m and lo <= rank <= hi]
        for p in FILL_PROPS:
            n = sum(1 for f in matched if f[p])
            share = f"{n / len(matched):.4f}" if matched else ""
            out.append([version, run["p856"]["raw_run"], run["finished_utc"][:10], band, p,
                        len(matched), n, share])
    return out


# ---- command line -------------------------------------------------------------

def cmd_fetch(a):
    raw_dir = a.raw_dir or es.default_fetch_dir(RAW_PREFIX)
    run = fetch(a.columns, a.p856_raw_dir, raw_dir,
                batch_sizes={"items": a.items_batch, "hop": a.hop_batch, "labels": a.labels_batch},
                spacing=a.spacing, attempts=a.attempts, retry_wait=a.retry_wait, timeout=a.timeout)
    print(f"{raw_dir}: " + ", ".join(f"{s} {run['stages'][s]['n_batches']} batches" for s in STAGES)
          + f", complete (finished {run['finished_utc']})")


def cmd_manifest(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    out, n = manifest(raw_dir, a.out)
    print(f"wrote {out}: {n} files")


def cmd_columns(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    rows, stats = facts_columns(raw_dir, a.columns)
    es.write_csv(a.out, FACT_COLS, rows)
    write_provenance(a.out, raw_dir, stats)
    print(f"wrote {a.out}: {len(rows)} rows from {raw_dir}; "
          + ", ".join(f"{k} {v}" for k, v in stats.items()))


def cmd_fill(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    rows = fill(a.facts, raw_dir)
    es.write_csv(a.out, FILL_COLS, rows)
    print(f"wrote {a.out}: {len(rows)} rows")


def parser():
    import argparse
    p = argparse.ArgumentParser(prog="wikidata_facts.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    raw_help = "default: the latest data/raw/wikidata-facts-YYYYMMDD/"
    c = sub.add_parser("fetch", help="NETWORK: ask WDQS, store each stage batch's response")
    c.add_argument("--columns", default=es.COLUMNS_OUT, help="its .json sidecar must match --p856-raw-dir")
    c.add_argument("--p856-raw-dir", help="default: the data/raw/ run the columns sidecar names (raw_run)")
    c.add_argument("--raw-dir", help="default: the latest incomplete data/raw/wikidata-facts-YYYYMMDD/, "
                                     "else data/raw/wikidata-facts-<today UTC>/")
    c.add_argument("--items-batch", type=int, default=BATCH_SIZES["items"])
    c.add_argument("--hop-batch", type=int, default=BATCH_SIZES["hop"])
    c.add_argument("--labels-batch", type=int, default=BATCH_SIZES["labels"])
    c.add_argument("--spacing", type=float, default=2.0, help="seconds between requests")
    c.add_argument("--attempts", type=int, default=5, help="tries per batch before the run stops")
    c.add_argument("--retry-wait", type=float, default=10.0,
                   help="seconds before the first retry, doubling after (max %d s)" % es.MAX_WAIT)
    c.add_argument("--timeout", type=float, default=90.0)
    c.set_defaults(func=cmd_fetch)
    c = sub.add_parser("manifest", help="raw run -> data/raw/<run>.sha256")
    c.add_argument("--raw-dir", help=raw_help)
    c.add_argument("--out", help="default: <raw-dir>.sha256")
    c.set_defaults(func=cmd_manifest)
    c = sub.add_parser("columns", help="raw run -> one row per name")
    c.add_argument("--raw-dir", help=raw_help)
    c.add_argument("--columns", default=es.COLUMNS_OUT, help="the columns file the run asked about")
    c.add_argument("--out", default=FACTS_OUT, help="its provenance goes next to it, as .json")
    c.set_defaults(func=cmd_columns)
    c = sub.add_parser("fill", help="facts file -> fill rate per rank band and property")
    c.add_argument("--facts", default=FACTS_OUT)
    c.add_argument("--raw-dir", help="the run the facts came from; " + raw_help)
    c.add_argument("--out", default=FILL_OUT)
    c.set_defaults(func=cmd_fill)
    return p


def main(argv):
    a = parser().parse_args(argv)
    try:
        a.func(a)
    except RunError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
