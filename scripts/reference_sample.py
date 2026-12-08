"""Human-labelled reference sample of Tranco names.

The design is the maintainer's decision of 2026-11-15:
400 names plus a 50-name blind second look, in three disjoint strata:

  refused   150 names with can_fetch false (of 1,692)
  news      100 allowed names with the probe's model-free news-like signal
            (Wikidata news/media P31 label, or a Curlie News path on a root listing;
            study/probe-20261113/analyze.py, rebuilt here from the current columns)
  other     150 allowed names without it, spread equally over 4 rank bands x
            recognized/unrecognized (recognized = a CrUX country list, a Wikidata
            root match or a Curlie root listing)

can_fetch is read only by `draw`. The labelling files (`labelling-first.csv`,
`labelling-second.csv`) carry order and name only, shuffled, so neither the stratum nor
the endpoint result can be read from them; the server never reads sample.csv.

Usage, from the repository root (stdlib only, python3 -I):
  python3 -I scripts/reference_sample.py draw [--seed 20261124] [--out-dir study/reference]
      -> sample.csv (name, rank, stratum, cell, population, drawn, weight, second_look),
         sample.json (seed, strata, input sha256s), labelling-first.csv, labelling-second.csv
  python3 -I scripts/reference_sample.py check [--out-dir ...]
      -> redraws from the stored seed and inputs, and fails unless sample.csv and both
         labelling files come out byte for byte, and no labelling or labels file has a
         can_fetch, stratum, cell or weight column
  python3 -I scripts/reference_sample.py agree [--out-dir ...]
      -> first/second-pass agreement and Cohen's kappa per field on the second-look names,
         for labels-second-blind.csv (as labelled) and labels-second.csv (after rule fixes)
  python3 -I scripts/reference_sample.py final [--out-dir ...]
      -> labels-final.csv: the first-pass labels, with adjudication.csv's row replacing the
         label wherever the maintainer settled a first/second disagreement; fails if a
         disagreement has no adjudication or a final label does not validate
  python3 -I scripts/reference_sample.py fetch [--raw-dir data/raw/reference-homepages-YYYYMMDD]
          [--no-shots] [--workers 12]
      NETWORK. GETs each sampled name's homepage with no Accept-Language header (https://,
      then https://www., then http://), keeps status, final URL, title, description, html
      lang and a text snippet in fetch.jsonl, and a headless-Chrome screenshot per name in
      shots/. Names already stored are skipped, so a rerun resumes. A host the local resolver
      sinkholes (0.0.0.0, a DNS filter's answer) is resolved by 1.1.1.1 and noted in public_dns.
      --refetch-blocked refetches only stored failures that such a filter caused, appending
      new records (the latest per name wins).
  python3 -I scripts/reference_sample.py details [--raw-dir ...]
      NETWORK. Fetches each working homepage again (no Accept-Language), keeps its HTML in
      pages/ and writes details.jsonl: headings, navigation link texts, up to 4,000 characters
      of page text. Stored names are skipped, except details written from a failed fetch that
      a later fetch replaced.
  uv run --with anthropic python -I scripts/reference_sample.py translate [--raw-dir ...]
      NETWORK, PAID (API key in ANTHROPIC_API_KEY). Translates the
      pages that are not plainly English with Claude Haiku 5.5: translation only, no
      classification (prompt and schema in translate.json); translations.jsonl.
  python3 -I scripts/reference_sample.py manifest [--raw-dir ...]
      -> data/raw/reference-homepages-YYYYMMDD.sha256
  python3 -I scripts/reference_sample.py serve [--port 8765] [--raw-dir ...]
      -> the labelling page on http://127.0.0.1:8765/ (first pass) and /?pass=second;
         every saved name is written at once to study/reference/labels-<pass>.csv
"""
import argparse, concurrent.futures, csv, datetime, glob, gzip, hashlib, html.parser, http.server, io, json
import os, random, re, shutil, socket, subprocess, sys, tempfile, threading, urllib.error, urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import haiku_names  # noqa: E402  (valid_language, languages: the labels.md v1 code check)

OUT_DIR = os.path.join(ROOT, "study", "reference")
INPUTS = {
    "domaininfo": "data/derived/domaininfo-names.csv",
    "crux": "data/derived/crux-features.csv",
    "wikidata_columns": "data/derived/wikidata-columns.csv",
    "wikidata_facts": "data/derived/wikidata-facts.csv",
    "curlie": "data/derived/curlie-columns.csv",
}
STRATA = {"refused": 150, "news": 100, "other": 150}
SECOND_LOOK = {"refused": 19, "news": 12, "other": 19}
BANDS = [("1-1k", 1, 1000), ("1k-10k", 1001, 10000), ("10k-50k", 10001, 50000), ("50k-100k", 50001, 100000)]
SAMPLE_COLS = ["name", "rank", "stratum", "cell", "population", "drawn", "weight", "second_look"]
LABELLING_COLS = ["order", "name"]
FORBIDDEN = {"can_fetch", "stratum", "cell", "population", "drawn", "weight", "rank"}

# The probe's news-like signal (study/probe-20261113/analyze.py, 2026-11-13), copied as is.
NEWS = re.compile(r"news|newspaper|magazine|broadcast|television|radio|periodical|journal|tabloid|press agency|media", re.I)
NOT_NEWS = re.compile(r"wikimedia|mediawiki|streaming media|social media|media player|multimedia|media file|media server", re.I)
CNEWS = {"News", "News_and_Media", "Newspapers", "Breaking_News", "News_Agencies", "Financial_Newspapers",
         "Magazines_and_Newspapers", "Nachrichten_und_Medien", "Aktuelle_Nachrichten", "Wirtschaftsnachrichten",
         "Zeitungen", "Noticias", "Noticias_y_medios", "Noticias_y_publicaciones", "Periódicos",
         "Notícias_e_Media", "Notizie", "Notizie_e_Media", "Periodici", "Actualité", "Actualités",
         "Actualité_et_médias", "Actualités_et_médias", "Journaux", "Journaux_régionaux", "Nieuws",
         "Nieuws_en_Media", "Dag-_en_Nieuwsbladen", "Nyheter", "Nyheter_och_media", "Dagstidningar", "Aviser",
         "Lokalaviser", "Riksaviser", "Regionsaviser", "Aktualności_i_media", "Ştiri_şi_media", "Gazeteler",
         "Новости_и_СМИ", "ニュース", "ニュースとメディア", "新聞", "新聞與媒體"}

# Label values, labels.md v1 (site_type, news_publisher, news_scope) and audience-rule.md.
SITE_TYPES = ["editorial", "reference", "community", "entertainment", "commerce", "corporate",
              "online_service", "infrastructure", "finance", "public_civic", "education_research",
              "adult", "gambling", "parked_spam", "unknown", "unavailable", "no_fit", "ambiguous"]
PUBLISHER = ["yes", "no", "unknown"]
SCOPE = ["general", "local", "specialist", "unknown"]
AUDIENCE = ["narrow", "regional", "broad", "unknown"]
# Audience regions for the human label (study/audience-rule.md, "Human reference label"). A
# region is recorded as named; it is not expanded into countries.
REGIONS = {
    "arab": "Arab world (Arab League countries)", "gulf": "Gulf states (GCC)", "maghreb": "Maghreb",
    "latam": "Latin America", "hispanic": "Spanish-speaking world", "lusophone": "Portuguese-speaking world",
    "francophone": "French-speaking world", "anglo": "English-speaking core (us gb ca au nz ie)",
    "dach": "Germany, Austria, Switzerland", "nordic": "Nordic countries", "benelux": "Benelux",
    "baltic": "Baltic states", "balkans": "Balkans", "cis": "post-Soviet states", "eu": "European Union",
    "africa": "sub-Saharan Africa", "south-asia": "South Asia", "southeast-asia": "Southeast Asia",
    "cee": "Central and Eastern Europe (pl cz sk hu ro bg si hr and neighbours; overlaps eu, baltic, balkans)",
    "east-asia": "East Asia (cn jp kr kp tw hk mo mn)",
    "oceania": "Oceania (au nz and the Pacific islands)",
}
PASSES = {"first": "human", "second": "human2"}
DRAFT_KEYS = {"site_type", "news_publisher", "news_scope", "language", "audience", "evidence", "_spent", "_v"}
LABEL_FIELDS = ["site_type", "news_publisher", "news_scope", "language", "audience_class",
                "audience_countries", "audience_region", "evidence"]


def label_cols(method):
    return (["order", "name"] + [f"{f}_{method}" for f in LABEL_FIELDS]
            + ["inspected_url", "labelled_at", "seconds"])


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(rel):
    # A hosting name's cl_cats cell passes csv's 128 KiB default; the limit is process-wide,
    # so it is restored afterwards.
    old = csv.field_size_limit(1 << 26)
    try:
        with open(os.path.join(ROOT, rel), newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    finally:
        csv.field_size_limit(old)


def csv_text(cols, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    for r in rows:
        w.writerow([r.get(c, "") for c in cols])
    return buf.getvalue()


def write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def band(rank):
    return next(b for b, lo, hi in BANDS if lo <= rank <= hi)


# ---------------------------------------------------------------- draw

def population():
    names = {r["name"]: {"rank": int(r["rank"]), "can_fetch": r["can_fetch"]} for r in read_csv(INPUTS["domaininfo"])}
    if any(v["can_fetch"] not in ("true", "false") for v in names.values()):
        sys.exit("domaininfo-names.csv: can_fetch must be true or false for every name")
    crux = {r["domain"] for r in read_csv(INPUTS["crux"]) if int(r["n_countries"] or 0) > 0}
    wd_root = {r["domain"] for r in read_csv(INPUTS["wikidata_columns"]) if r["wd_match_kind"] == "root"}
    wd_news = set()
    for r in read_csv(INPUTS["wikidata_facts"]):
        labels = {s for part in (r["wd_p31_label"] or "").split(";") for s in part.split("|") if s}
        if any(NEWS.search(l) and not NOT_NEWS.search(l) for l in labels):
            wd_news.add(r["domain"])
    cl_root, cl_news = set(), set()
    for r in read_csv(INPUTS["curlie"]):
        if r["cl_match_kind"] == "root":
            cl_root.add(r["domain"])
            # A root row's cl_cats holds the root listings' paths only (curlie.py, best kind).
            if any(CNEWS & set(p.split("/")) for p in (r["cl_cats"] or "").split(";")):
                cl_news.add(r["domain"])
    out = {}
    for n, v in names.items():
        if v["can_fetch"] == "false":
            stratum, cell = "refused", "refused"
        elif n in wd_news or n in cl_news:
            stratum, cell = "news", "news"
        else:
            rec = "recognized" if (n in crux or n in wd_root or n in cl_root) else "unrecognized"
            stratum, cell = "other", f"{band(v['rank'])}/{rec}"
        out[n] = {"rank": v["rank"], "stratum": stratum, "cell": cell}
    stats = {"names": len(names), "wikidata_news": len(wd_news & set(names)),
             "curlie_news": len(cl_news & set(names)), "news_like": len((wd_news | cl_news) & set(names))}
    return out, stats


def allocate(cells, total):
    """Equal allocation over cells; the remainder goes to the first cells in order."""
    base, extra = divmod(total, len(cells))
    return {c: base + (i < extra) for i, c in enumerate(cells)}


def draw(seed):
    pop, stats = population()
    rng = random.Random(seed)
    cells = {}
    for n in sorted(pop, key=lambda n: pop[n]["rank"]):
        cells.setdefault(pop[n]["cell"], []).append(n)
    other_cells = [f"{b}/{r}" for b, _, _ in BANDS for r in ("recognized", "unrecognized")]
    want = {"refused": STRATA["refused"], "news": STRATA["news"]}
    want.update(allocate(other_cells, STRATA["other"]))
    rows = []
    for cell in ["refused", "news"] + other_cells:
        members = cells.get(cell, [])
        k = min(want[cell], len(members))
        for n in sorted(rng.sample(members, k), key=lambda n: pop[n]["rank"]):
            rows.append({"name": n, "rank": pop[n]["rank"], "stratum": pop[n]["stratum"], "cell": cell,
                         "population": len(members), "drawn": k, "weight": f"{len(members) / k:.6f}"})
    for stratum, k in SECOND_LOOK.items():
        chosen = set(rng.sample([r["name"] for r in rows if r["stratum"] == stratum], k))
        for r in rows:
            if r["stratum"] == stratum:
                r["second_look"] = "yes" if r["name"] in chosen else r.get("second_look", "no")
    first = [r["name"] for r in rows]
    rng.shuffle(first)
    second = [r["name"] for r in rows if r["second_look"] == "yes"]
    rng.shuffle(second)
    lab1 = [{"order": i + 1, "name": n} for i, n in enumerate(first)]
    lab2 = [{"order": i + 1, "name": n} for i, n in enumerate(second)]
    meta = {
        "seed": seed, "strata": STRATA, "second_look": SECOND_LOOK,
        "other_cells": want, "population": {c: len(v) for c, v in sorted(cells.items())},
        "signal": stats, "inputs": {k: {"path": p, "sha256": sha256_file(os.path.join(ROOT, p))} for k, p in INPUTS.items()},
        "recognized": "a CrUX country list, a Wikidata root match or a Curlie root listing",
        "weight": "population of the cell / names drawn from it (inverse inclusion probability)",
    }
    return rows, lab1, lab2, meta


def cmd_draw(a):
    rows, lab1, lab2, meta = draw(a.seed)
    os.makedirs(a.out_dir, exist_ok=True)
    write_atomic(os.path.join(a.out_dir, "sample.csv"), csv_text(SAMPLE_COLS, rows))
    write_atomic(os.path.join(a.out_dir, "labelling-first.csv"), csv_text(LABELLING_COLS, lab1))
    write_atomic(os.path.join(a.out_dir, "labelling-second.csv"), csv_text(LABELLING_COLS, lab2))
    write_atomic(os.path.join(a.out_dir, "sample.json"), json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    by = {}
    for r in rows:
        by[r["cell"]] = by.get(r["cell"], 0) + 1
    print(f"drew {len(rows)} names, {len(lab2)} for the second look; seed {a.seed}")
    for c, k in by.items():
        print(f"  {c:<26} {k:>4} of {meta['population'][c]:>6}")
    print(f"news-like signal: {meta['signal']}")


def cmd_check(a):
    meta = json.load(open(os.path.join(a.out_dir, "sample.json"), encoding="utf-8"))
    bad = []
    for k, v in meta["inputs"].items():
        if sha256_file(os.path.join(ROOT, v["path"])) != v["sha256"]:
            bad.append(f"input changed since the draw: {v['path']}")
    rows, lab1, lab2, _ = draw(meta["seed"])
    for fname, text in [("sample.csv", csv_text(SAMPLE_COLS, rows)),
                        ("labelling-first.csv", csv_text(LABELLING_COLS, lab1)),
                        ("labelling-second.csv", csv_text(LABELLING_COLS, lab2))]:
        if open(os.path.join(a.out_dir, fname), encoding="utf-8", newline="").read() != text:
            bad.append(f"{fname} does not reproduce from seed {meta['seed']}")
    for path in sorted(glob.glob(os.path.join(a.out_dir, "labelling-*.csv")) + glob.glob(os.path.join(a.out_dir, "labels-*.csv"))):
        cols = next(csv.reader(open(path, encoding="utf-8")))
        leak = [c for c in cols if c in FORBIDDEN or "can_fetch" in c]
        if leak:
            bad.append(f"{os.path.basename(path)} carries {leak}")
    for path in sorted(glob.glob(os.path.join(a.out_dir, "drafts-*.json"))):
        keys = {k for d in json.load(open(path, encoding="utf-8")).values() for k in d}
        if keys - DRAFT_KEYS:
            bad.append(f"{os.path.basename(path)} carries {sorted(keys - DRAFT_KEYS)}")
    if os.path.exists(os.path.join(a.out_dir, ADJ_FILE)) and not os.path.exists(os.path.join(a.out_dir, FINAL_FILE)):
        bad.append(f"{ADJ_FILE} exists but {FINAL_FILE} does not: run `final`")
    if os.path.exists(os.path.join(a.out_dir, FINAL_FILE)):
        rows, errs = build_final(a.out_dir)
        bad += errs
        if not errs and open(os.path.join(a.out_dir, FINAL_FILE), encoding="utf-8", newline="").read() != csv_text(final_cols(), rows):
            bad.append(f"{FINAL_FILE} is stale: rerun `final`")
    print("\n".join(bad) if bad else f"ok: sample and labelling files reproduce from seed {meta['seed']}; no blinding leak")
    sys.exit(1 if bad else 0)


# ---------------------------------------------------------------- agreement and final labels
# The second look measures test-retest agreement; the
# maintainer then settles each remaining disagreement in adjudication.csv (labels.md,
# "Evidence and recording"). labels-final.csv is the first pass with those rows replaced.

FINAL_FILE = "labels-final.csv"
ADJ_FILE = "adjudication.csv"
COMPARED = [f for f in LABEL_FIELDS if f != "evidence"]


def read_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def kappa(a, b):
    """Two equal-length label lists -> (observed agreement, Cohen's kappa).
    Kappa is 1.0 when both raters use one identical value throughout (no chance term)."""
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = {}, {}
    for x in a:
        ca[x] = ca.get(x, 0) + 1
    for y in b:
        cb[y] = cb.get(y, 0) + 1
    pe = sum(c * cb.get(k, 0) for k, c in ca.items()) / (n * n)
    return po, (1.0 if po == 1 else float("nan")) if pe == 1 else (po - pe) / (1 - pe)


def agreement(first, second):
    """first: rows with *_human columns; second: rows with *_human2, for the second-look names.
    -> list of (field, n, agreeing, observed, kappa)."""
    f = {r["name"]: r for r in first}
    names = [r["name"] for r in second]
    missing = [n for n in names if n not in f]
    if missing:
        raise ValueError(f"second-look names missing from the first pass: {missing}")
    s = {r["name"]: r for r in second}
    get = lambda n, fld, m: (f if m == "human" else s)[n][f"{fld}_{m}"]
    aud = lambda n, m: ":".join(get(n, x, m) for x in ("audience_class", "audience_countries", "audience_region"))
    out = []

    def add(label, ns, fa, fb):
        a, b = [fa(n) for n in ns], [fb(n) for n in ns]
        po, k = kappa(a, b) if ns else (float("nan"), float("nan"))
        out.append((label, len(ns), sum(x == y for x, y in zip(a, b)), po, k))

    for fld in ("site_type", "news_publisher", "language", "audience_class"):
        add(fld, names, lambda n, fld=fld: get(n, fld, "human"), lambda n, fld=fld: get(n, fld, "human2"))
    both = [n for n in names if get(n, "news_publisher", "human") == "yes" == get(n, "news_publisher", "human2")]
    add("news_scope (both yes)", both, lambda n: get(n, "news_scope", "human"), lambda n: get(n, "news_scope", "human2"))
    add("audience (class, countries, region)", names, lambda n: aud(n, "human"), lambda n: aud(n, "human2"))
    same = lambda n, m: tuple(get(n, x, m) for x in COMPARED)
    add("all fields", names, lambda n: same(n, "human"), lambda n: same(n, "human2"))
    return out


def cmd_agree(a):
    first = read_rows(os.path.join(a.out_dir, "labels-first.csv"))
    for fname, what in [("labels-second-blind.csv", "as labelled, blind"), ("labels-second.csv", "after rule fixes")]:
        path = os.path.join(a.out_dir, fname)
        if not os.path.exists(path):
            continue
        print(f"{fname} ({what})")
        print("| Field | Names | Agree | Observed | Kappa |\n|---|---|---|---|---|")
        for label, n, k_agree, po, k in agreement(first, read_rows(path)):
            print(f"| {label} | {n} | {k_agree} | {po:.0%} | {k:.2f} |")
        print()


def final_cols():
    return ["order", "name"] + [f"{f}_final" for f in LABEL_FIELDS] + ["source"]


def build_final(out_dir, valid_countries=None):
    """-> (labels-final rows, errors). Every second-look name whose label differs between the
    passes must have an adjudication row; every adjudication row must name a labelled name."""
    first = read_rows(os.path.join(out_dir, "labels-first.csv"))
    second = {r["name"]: r for r in read_rows(os.path.join(out_dir, "labels-second.csv"))}
    adj_path = os.path.join(out_dir, ADJ_FILE)
    adj_rows = read_rows(adj_path) if os.path.exists(adj_path) else []
    cc = set(valid_countries if valid_countries is not None else countries())
    errs, adj = [], {}
    for r in adj_rows:
        if r["name"] in adj:
            errs.append(f"{ADJ_FILE}: {r['name']} appears twice")
        adj[r["name"]] = r
    names = {r["name"] for r in first}
    first_by = {r["name"]: r for r in first}
    for n in adj:
        if n not in names:
            errs.append(f"{ADJ_FILE}: {n} is not in labels-first.csv")
        elif n not in second:
            errs.append(f"{ADJ_FILE}: {n} was not in the second look")
        elif all(first_by[n][f"{f}_human"] == second[n][f"{f}_human2"] for f in COMPARED):
            errs.append(f"{ADJ_FILE}: {n} has no disagreement to settle")
    rows = []
    for r in first:
        n = r["name"]
        s = second.get(n)
        if s and n not in adj and any(r[f"{f}_human"] != s[f"{f}_human2"] for f in COMPARED):
            errs.append(f"{n}: the passes disagree and {ADJ_FILE} has no row for it")
        src = adj.get(n)
        row = {"order": r["order"], "name": n, "source": "adjudicated" if src else "first"}
        for f in LABEL_FIELDS:
            row[f"{f}_final"] = (src[f] if src else r[f"{f}_human"]).strip()
        bad = validate(dict(row, _method="final"), cc)
        errs += [f"{n}: {e}" for e in bad]
        rows.append(row)
    return rows, errs


def cmd_final(a):
    rows, errs = build_final(a.out_dir)
    if errs:
        print("\n".join(errs))
        sys.exit(1)
    write_atomic(os.path.join(a.out_dir, FINAL_FILE), csv_text(final_cols(), rows))
    print(f"{FINAL_FILE}: {len(rows)} names, {sum(r['source'] == 'adjudicated' for r in rows)} adjudicated")


# ---------------------------------------------------------------- fetch

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
MAX_BYTES = 2_000_000

# A DNS filter on the fetching machine (NextDNS there blocks .ru, .cn and many ad and tracker
# names) answers 0.0.0.0 for a blocked host, and the fetch then fails as "connection refused",
# which reads like a dead site. fetch and details therefore resolve such a host through a public
# resolver and record it under "public_dns". A host the local resolver does not sinkhole is
# resolved as before, so on an unfiltered machine nothing changes.
SINKHOLES = {"0.0.0.0", "::", "127.0.0.1", "::1"}
PUBLIC_RESOLVER = "1.1.1.1"
_real_getaddrinfo = socket.getaddrinfo
_public_cache = {}
_public_lock = threading.Lock()
_dns_used = threading.local()


def public_a(host):
    """The host's A records from the public resolver (via dig, so stdlib only), sinkholes dropped."""
    with _public_lock:
        if host in _public_cache:
            return _public_cache[host]
    try:
        out = subprocess.run(["dig", f"@{PUBLIC_RESOLVER}", "+short", "+time=3", "+tries=2", host, "A"],
                             capture_output=True, text=True, timeout=30).stdout.split()
    except (OSError, subprocess.TimeoutExpired):
        out = []
    ips = [x for x in out if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", x) and x not in SINKHOLES]
    with _public_lock:
        _public_cache[host] = ips
    return ips


def sinkholed(infos):
    """True when every address the local resolver gave is a sinkhole."""
    return bool(infos) and all(i[4][0] in SINKHOLES for i in infos)


def locally_filtered(host):
    """The local resolver sinkholes the host while the public resolver has a real address."""
    try:
        infos = _real_getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except OSError:
        return False
    return sinkholed(infos) and bool(public_a(host))


def getaddrinfo_unfiltered(host, port, family=0, type=0, proto=0, flags=0):
    """socket.getaddrinfo, but a host the local resolver sinkholes goes to the public resolver."""
    infos = _real_getaddrinfo(host, port, family, type, proto, flags)
    if isinstance(host, str) and host != "localhost" and family in (0, socket.AF_INET) and sinkholed(infos):
        ips = public_a(host)
        if ips:
            used = getattr(_dns_used, "hosts", None)
            if used is not None:
                used[host] = ips[0]
            return [(socket.AF_INET, type or socket.SOCK_STREAM, proto or socket.IPPROTO_TCP, "",
                     (ips[0], int(port) if str(port).isdigit() else 0))]
    return infos


def unfiltered_dns():
    socket.getaddrinfo = getaddrinfo_unfiltered


def start_dns_record():
    _dns_used.hosts = {}


def dns_record(out):
    """Add the hosts resolved publicly during this request to its record."""
    hosts = getattr(_dns_used, "hosts", None) or {}
    if hosts:
        out["public_dns"] = {"resolver": PUBLIC_RESOLVER, "hosts": dict(sorted(hosts.items()))}
    return out


class PageParser(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = ""; self.title = ""; self.desc = ""; self.site = ""; self.content_lang = ""
        self.refresh = ""; self._in_title = False; self._skip = 0; self.text = []

    def handle_starttag(self, tag, attrs):
        d = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html" and not self.lang:
            self.lang = d.get("lang", "") or d.get("xml:lang", "")
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = (d.get("name") or d.get("property") or d.get("http-equiv") or "").lower()
            if key in ("description", "og:description") and not self.desc:
                self.desc = d.get("content", "")
            elif key == "og:site_name":
                self.site = d.get("content", "")
            elif key == "content-language":
                self.content_lang = d.get("content", "")
            elif key == "refresh":
                self.refresh = d.get("content", "")
        if tag in ("script", "style", "noscript", "svg", "template"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in ("script", "style", "noscript", "svg", "template") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            s = " ".join(data.split())
            if s and sum(len(t) for t in self.text) < 1500:
                self.text.append(s)


def fetch_one(name):
    start_dns_record()
    rec = {"name": name, "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "attempts": []}
    for url in (f"https://{name}/", f"https://www.{name}/", f"http://{name}/"):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.8"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read(MAX_BYTES)
                status, final, ctype = resp.status, resp.geturl(), resp.headers.get("Content-Type", "")
                hdr_lang = resp.headers.get("Content-Language", "")
        except urllib.error.HTTPError as e:
            status, final, ctype, hdr_lang = e.code, e.geturl() or url, e.headers.get("Content-Type", ""), e.headers.get("Content-Language", "")
            try:
                body = e.read(MAX_BYTES) if e.fp else b""
            except Exception:  # the error body itself timed out or was cut off
                body = b""
        except Exception as e:  # DNS, TLS, timeout, reset
            rec["attempts"].append({"url": url, "error": f"{type(e).__name__}: {e}"[:200]})
            continue
        m = re.search(rb"charset=[\"']?([\w-]+)", ctype.encode() + b" " + body[:2000], re.I)
        try:
            text = body.decode(m.group(1).decode() if m else "utf-8", "replace")
        except LookupError:
            text = body.decode("utf-8", "replace")
        p = PageParser()
        try:
            p.feed(text)
        except Exception:
            pass
        rec["attempts"].append({"url": url, "status": status})
        rec.update({"url": url, "status": status, "final_url": final, "content_type": ctype.split(";")[0],
                    "html_lang": p.lang.strip(), "content_language": (hdr_lang or p.content_lang).strip(),
                    "title": " ".join(p.title.split())[:300], "description": " ".join(p.desc.split())[:500],
                    "site_name": p.site[:200], "meta_refresh": p.refresh[:300],
                    "snippet": " ".join(p.text)[:1500], "bytes": len(body)})
        if status < 400:
            break
    if "url" not in rec:
        rec["error"] = rec["attempts"][-1]["error"]
    return dns_record(rec)


def screenshot(name, url, shots, resolve=None):
    """resolve: {host: ip} for hosts the local resolver sinkholes (Chrome --host-resolver-rules)."""
    png = os.path.join(shots, f"{name}.png")
    jpg = os.path.join(shots, f"{name}.jpg")
    if os.path.exists(jpg):
        return "exists"
    prof = tempfile.mkdtemp(prefix="refshot-")
    try:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--mute-audio",
                        "--no-first-run", "--no-default-browser-check", f"--user-data-dir={prof}",
                        "--window-size=1366,1000", "--virtual-time-budget=10000", f"--screenshot={png}"]
                       + ([f"--host-resolver-rules={', '.join(f'MAP {h} {ip}' for h, ip in resolve.items())}"] if resolve else [])
                       + [url],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    except subprocess.TimeoutExpired:
        return "timeout"
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    if not os.path.exists(png):
        return "failed"
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70", png, "--out", jpg],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(png)
    return "ok" if os.path.exists(jpg) else "failed"


def default_raw_dir(create=False):
    """The latest stored fetch; with create, today's new one when none exists."""
    found = sorted(glob.glob(os.path.join(ROOT, "data/raw/reference-homepages-*/")))
    if found:
        return found[-1].rstrip("/")
    if not create:
        return None
    return os.path.join(ROOT, "data/raw", "reference-homepages-" + datetime.date.today().strftime("%Y%m%d"))


def sample_names():
    """Every name to label: the first pass holds the second look's names too."""
    return [r["name"] for r in csv.DictReader(open(os.path.join(OUT_DIR, "labelling-first.csv"), encoding="utf-8"))]


def load_fetch(raw):
    path = os.path.join(raw, "fetch.jsonl")
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                out[r["name"]] = r
    return out


def blocked_failures(done):
    """Stored failures whose host the local resolver sinkholes but the public one resolves."""
    return [n for n in sample_names() if n in done and "url" not in done[n] and "public_dns" not in done[n]
            and (locally_filtered(n) or locally_filtered("www." + n))]


def shot_resolve(rec):
    """Public addresses for every host of a record's redirect chain that the local resolver sinkholes."""
    hosts = dict((rec.get("public_dns") or {}).get("hosts", {}))
    final = urllib.parse.urlsplit(rec.get("final_url") or "").hostname
    if final and final not in hosts and locally_filtered(final):
        hosts[final] = public_a(final)[0]
    return hosts


def cmd_fetch(a):
    raw = a.raw_dir or default_raw_dir(create=True)
    shots = os.path.join(raw, "shots")
    os.makedirs(shots, exist_ok=True)
    unfiltered_dns()
    done = load_fetch(raw)
    if a.refetch_blocked:
        todo = blocked_failures(done)
        print(f"refetching {len(todo)} failures the local DNS filter caused")
        if not todo:
            return
        run = os.path.join(raw, "run.json")
        meta = json.load(open(run, encoding="utf-8")) if os.path.exists(run) else {}
        meta.setdefault("refetches", []).append({
            "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "why": "the fetching machine's DNS filter answered 0.0.0.0 for these names, so the first fetch failed as connection refused",
            "how": f"hosts the local resolver sinkholes are resolved by {PUBLIC_RESOLVER}; the new record is appended "
                   "(the latest record per name wins) and keeps the old one's time in refetch_of",
            "names": todo})
        write_atomic(run, json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    else:
        todo = [n for n in sample_names() if n not in done]
    run = os.path.join(raw, "run.json")
    if not os.path.exists(run):
        write_atomic(run, json.dumps({
            "started": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "vantage": "maintainer's machine (local network, not the vps)", "user_agent": UA,
            "accept_language": "none sent (labels.md Field 3, content methods)",
            "order": "https://name/, https://www.name/, http://name/; first status below 400 wins",
            "screenshots": "headless Google Chrome, fresh profile, 1366x1000, 10 s virtual time; Chrome sends its own Accept-Language",
        }, indent=2) + "\n")
    lock = threading.Lock()
    print(f"fetching {len(todo)} homepages ({len(done)} already stored)")
    with open(os.path.join(raw, "fetch.jsonl"), "a", encoding="utf-8") as f, \
            concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        for i, rec in enumerate(ex.map(fetch_one, todo), 1):
            if a.refetch_blocked:
                rec["refetch_of"] = done[rec["name"]].get("fetched_at", "")
            with lock:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
                done[rec["name"]] = rec
            if i % 50 == 0:
                print(f"  {i}/{len(todo)}")
    if a.no_shots:
        return
    if not os.path.exists(CHROME):
        sys.exit(f"no Chrome at {CHROME}; rerun with --no-shots")
    names = todo if a.refetch_blocked else sample_names()
    jobs = [(n, (done[n].get("final_url") or f"https://{n}/"), shot_resolve(done[n])) for n in names
            if not os.path.exists(os.path.join(shots, f"{n}.jpg"))]
    print(f"screenshots: {len(jobs)} to take")
    counts = {}
    with concurrent.futures.ThreadPoolExecutor(a.shot_workers) as ex:
        for i, res in enumerate(ex.map(lambda j: screenshot(j[0], j[1], shots, j[2]), jobs), 1):
            counts[res] = counts.get(res, 0) + 1
            if i % 25 == 0:
                print(f"  {i}/{len(jobs)} {counts}")
    print(f"screenshots done: {counts}")


def cmd_manifest(a):
    raw = (a.raw_dir or default_raw_dir() or "").rstrip("/")
    if not raw:
        sys.exit("no data/raw/reference-homepages-*/ to hash")
    base = os.path.dirname(raw)
    lines = []
    for p in sorted(glob.glob(os.path.join(raw, "**", "*"), recursive=True)):
        if os.path.isfile(p):
            lines.append(f"{sha256_file(p)}  {os.path.relpath(p, base)}")
    out = raw.rstrip("/") + ".sha256"
    write_atomic(out, "\n".join(lines) + "\n")
    print(f"{len(lines)} files -> {os.path.relpath(out, ROOT)}")


# ---------------------------------------------------------------- details and translation

class DetailParser(html.parser.HTMLParser):
    """Headings, navigation link texts and a longer text excerpt: the site's own words."""
    SKIP = ("script", "style", "noscript", "svg", "template")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.headings, self.nav, self.links, self.text = [], [], [], []
        self._skip = 0; self._h = None; self._a = None; self._navdepth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        elif tag in ("h1", "h2", "h3"):
            self._h = []
        elif tag in ("nav", "header"):
            self._navdepth += 1
        elif tag == "a":
            self._a = []

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        elif tag in ("h1", "h2", "h3") and self._h is not None:
            t = " ".join(" ".join(self._h).split())
            if t and t not in self.headings and len(self.headings) < 20:
                self.headings.append(t[:160])
            self._h = None
        elif tag in ("nav", "header") and self._navdepth:
            self._navdepth -= 1
        elif tag == "a" and self._a is not None:
            t = " ".join(" ".join(self._a).split())
            if t and len(t) <= 60:
                target = self.nav if self._navdepth else self.links
                if t not in target and len(target) < 40:
                    target.append(t)
            self._a = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._h is not None:
            self._h.append(data)
        if self._a is not None:
            self._a.append(data)
        s = " ".join(data.split())
        if s and sum(len(t) + 1 for t in self.text) < 4000:
            self.text.append(s)


def details_one(rec, pages):
    """Fetch the stored homepage again (no Accept-Language), keep its HTML, extract details."""
    start_dns_record()
    name = rec["name"]
    out = {"name": rec["name"], "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    url = rec.get("final_url") or rec.get("url")
    if not url or rec.get("error"):
        out["error"] = "no homepage in the first fetch"
        return out
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body, ctype, status = resp.read(MAX_BYTES), resp.headers.get("Content-Type", ""), resp.status
    except urllib.error.HTTPError as e:
        status, ctype = e.code, e.headers.get("Content-Type", "")
        try:
            body = e.read(MAX_BYTES) if e.fp else b""
        except Exception:
            body = b""
    except Exception as e:
        out["error"] = f"{type(e).__name__}: {e}"[:200]
        return out
    with gzip.open(os.path.join(pages, f"{name}.html.gz"), "wb") as f:
        f.write(body)
    m = re.search(rb"charset=[\"']?([\w-]+)", ctype.encode() + b" " + body[:2000], re.I)
    try:
        text = body.decode(m.group(1).decode() if m else "utf-8", "replace")
    except LookupError:
        text = body.decode("utf-8", "replace")
    p = DetailParser()
    try:
        p.feed(text)
    except Exception:
        pass
    out.update({"url": url, "status": status, "headings": p.headings, "nav": p.nav or p.links[:25],
                "text": " ".join(p.text)[:4000]})
    return dns_record(out)


def load_jsonl(path):
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                out[r["name"]] = r
    return out


def details_stale(fetch, det):
    """No details yet, or details written from a failed fetch that a later fetch replaced."""
    if det is None:
        return True
    return "error" in det and "url" in fetch and not fetch.get("error") and det.get("fetched_at", "") < fetch.get("fetched_at", "")


def cmd_details(a):
    raw = a.raw_dir or default_raw_dir()
    if not raw:
        sys.exit("run fetch first")
    pages = os.path.join(raw, "pages")
    os.makedirs(pages, exist_ok=True)
    fetched = load_fetch(raw)
    path = os.path.join(raw, "details.jsonl")
    unfiltered_dns()
    done = load_jsonl(path)
    todo = [fetched[n] for n in sample_names() if n in fetched and details_stale(fetched[n], done.get(n))]
    print(f"details: {len(todo)} to fetch ({len(done)} stored)", flush=True)
    with open(path, "a", encoding="utf-8") as f, concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        for i, rec in enumerate(ex.map(lambda r: details_one(r, pages), todo), 1):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
            if i % 50 == 0:
                print(f"  {i}/{len(todo)}", flush=True)


TRANSLATE_MODEL = "claude-haiku-5-5"
TRANSLATE_PROMPT = (
    "You translate the visible text of a website's homepage into English for a researcher who "
    "will judge the site themselves.\n\n"
    "Translate only. Do not describe, summarise, classify, explain or add anything, and do not "
    "say what kind of site it is. Keep brand and proper names as they are. If a field is already "
    "in English, return it unchanged. Keep the order and number of items in every list. Name the "
    "source language as an English word (\"Polish\", \"Japanese\", \"English\", or \"mixed\").")
TRANSLATE_SCHEMA = {
    "type": "object",
    "properties": {
        "source_language": {"type": "string"},
        "title": {"type": "string"}, "description": {"type": "string"},
        "headings": {"type": "array", "items": {"type": "string"}},
        "nav": {"type": "array", "items": {"type": "string"}},
        "text": {"type": "string"},
    },
    "required": ["source_language", "title", "description", "headings", "nav", "text"],
    "additionalProperties": False,
}


def needs_translation(fetch, det):
    lang = (fetch.get("html_lang") or fetch.get("content_language") or "").lower()
    blob = " ".join([fetch.get("title", ""), fetch.get("description", ""), det.get("text", "")])
    if not blob.strip():
        return False
    non_ascii = sum(ord(c) > 127 for c in blob) / max(len(blob), 1)
    return not (lang.startswith("en") and non_ascii < 0.02)


def translate_one(client, fetch, det):
    import anthropic
    fields = {"title": fetch.get("title", ""), "description": fetch.get("description", ""),
              "headings": det.get("headings", []), "nav": det.get("nav", []),
              "text": det.get("text") or fetch.get("snippet", "")}
    out = {"name": fetch["name"], "model": TRANSLATE_MODEL,
           "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    try:
        r = client.messages.create(
            model=TRANSLATE_MODEL, max_tokens=16000, system=TRANSLATE_PROMPT,
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": TRANSLATE_SCHEMA}},
            messages=[{"role": "user", "content": json.dumps(fields, ensure_ascii=False)}])
    except anthropic.APIStatusError as e:
        out["error"] = f"HTTP {e.status_code}: {e.message}"[:300]
        return out
    except anthropic.APIConnectionError as e:
        out["error"] = f"connection: {e}"[:300]
        return out
    out["stop_reason"] = r.stop_reason
    out["usage"] = {"input": r.usage.input_tokens, "output": r.usage.output_tokens}
    if r.stop_reason != "end_turn":
        out["error"] = f"stop_reason {r.stop_reason}"
        return out
    text = next((b.text for b in r.content if b.type == "text"), "")
    try:
        out["translation"] = json.loads(text)
    except ValueError:
        out["error"] = "malformed JSON"
    return out


def cmd_translate(a):
    try:
        import anthropic
    except ImportError:
        sys.exit("the anthropic package is not importable here: uv run --with anthropic python -I scripts/reference_sample.py translate")
    raw = a.raw_dir or default_raw_dir()
    fetched = load_fetch(raw)
    det = load_jsonl(os.path.join(raw, "details.jsonl"))
    path = os.path.join(raw, "translations.jsonl")
    done = {n: r for n, r in load_jsonl(path).items() if "translation" in r}
    run = os.path.join(raw, "translate.json")
    if not os.path.exists(run):
        write_atomic(run, json.dumps({"model": TRANSLATE_MODEL, "effort": "low", "prompt": TRANSLATE_PROMPT,
                                      "prompt_sha256": hashlib.sha256(TRANSLATE_PROMPT.encode()).hexdigest(),
                                      "schema": TRANSLATE_SCHEMA,
                                      "input": "title and description from fetch.jsonl; headings, nav and text from details.jsonl",
                                      "scope": "names whose page is not plainly English"}, indent=2) + "\n")
    todo = [n for n in sample_names() if n in fetched and n not in done
            and needs_translation(fetched[n], det.get(n, {}))]
    print(f"translate: {len(todo)} pages ({len(done)} stored)", flush=True)
    client = anthropic.Anthropic(max_retries=4, timeout=300.0)
    counts = {}
    with open(path, "a", encoding="utf-8") as f, concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        for i, rec in enumerate(ex.map(lambda n: translate_one(client, fetched[n], det.get(n, {})), todo), 1):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
            k = "ok" if "translation" in rec else rec.get("error", "?")[:40]
            counts[k] = counts.get(k, 0) + 1
            if i % 25 == 0:
                print(f"  {i}/{len(todo)} {counts}", flush=True)
    print(f"translate done: {counts}", flush=True)


# ---------------------------------------------------------------- serve

def countries():
    # M49 has no Kosovo; CrUX reports it as xk (the only CrUX code missing from the list), so
    # audience labels accept it too.
    return [r["country"] for r in read_csv("config/country-m49.csv")] + ["xk"]


def validate(rec, valid_countries):
    """One label record -> list of problems (empty when it may be saved)."""
    errs = []
    m = rec.get("_method")
    get = lambda f: (rec.get(f"{f}_{m}") or "").strip()
    st, pub, scope, lang = get("site_type"), get("news_publisher"), get("news_scope"), get("language")
    aud, cc, reg = get("audience_class"), get("audience_countries"), get("audience_region")
    if st not in SITE_TYPES: errs.append("site_type")
    if pub not in PUBLISHER: errs.append("news_publisher")
    if pub == "yes" and scope not in SCOPE: errs.append("news_scope")
    if pub != "yes" and scope: errs.append("news_scope must be empty unless publisher is yes")
    if not haiku_names.valid_language(lang): errs.append("language")
    if aud not in AUDIENCE: errs.append("audience_class")
    codes = [c for c in cc.split(";") if c]
    regions = [r for r in reg.split(";") if r]
    if len(codes) > 3 or len(set(codes)) != len(codes) or not all(c in valid_countries for c in codes):
        errs.append("audience_countries (up to 3 known codes)")
    if aud == "narrow" and not codes:
        errs.append("audience_countries (narrow needs 1 to 3)")
    if aud == "unknown" and codes:
        errs.append("audience_countries must be empty when unknown")
    if aud == "regional" and not (1 <= len(regions) <= 2 and len(set(regions)) == len(regions)
                                  and all(r in REGIONS for r in regions)):
        errs.append("audience_region (regional needs 1 or 2 known regions)")
    if aud != "regional" and regions:
        errs.append("audience_region must be empty unless regional")
    if st == "unavailable" and (pub != "unknown" or scope or lang != "unknown"):
        errs.append("unavailable needs news_publisher unknown, no scope and language unknown (labels.md)")
    if st in ("no_fit", "ambiguous") and not get("evidence"):
        errs.append(f"evidence (labels.md: {'say what the site is' if st == 'no_fit' else 'name both candidates'})")
    return errs


class Store:
    def __init__(self, raw):
        self.raw = raw
        self.fetch = load_fetch(raw) if raw else {}
        self.details = load_jsonl(os.path.join(raw, "details.jsonl")) if raw else {}
        self.translations = load_jsonl(os.path.join(raw, "translations.jsonl")) if raw else {}
        self.lock = threading.Lock()
        self.countries = set(countries())

    def items(self, pas):
        rows = list(csv.DictReader(open(os.path.join(OUT_DIR, f"labelling-{pas}.csv"), encoding="utf-8")))
        out = []
        for r in rows:
            f = self.fetch.get(r["name"], {})
            keep = {k: f.get(k, "") for k in ("status", "final_url", "url", "title", "description", "site_name",
                                              "html_lang", "content_language", "meta_refresh", "snippet", "error",
                                              "fetched_at")}
            keep["shot"] = os.path.exists(os.path.join(self.raw or "", "shots", f"{r['name']}.jpg"))
            d = self.details.get(r["name"], {})
            keep.update({k: d.get(k) for k in ("headings", "nav", "text") if d.get(k)})
            t = self.translations.get(r["name"], {}).get("translation")
            if t and t.get("source_language", "").lower() != "english":
                keep["translation"] = t
            out.append({"order": int(r["order"]), "name": r["name"], "fetch": keep})
        return out

    def path(self, pas):
        return os.path.join(OUT_DIR, f"labels-{pas}.csv")

    def drafts_path(self, pas):
        return os.path.join(OUT_DIR, f"drafts-{pas}.json")

    def drafts(self, pas):
        p = self.drafts_path(pas)
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}

    def names(self, pas):
        return {r["name"]: int(r["order"]) for r in csv.DictReader(open(os.path.join(OUT_DIR, f"labelling-{pas}.csv"), encoding="utf-8"))}

    def answer(self, pas, body):
        """One write from the page: the whole answer for one name, with a version.

        The answer is kept in drafts-<pass>.json; when the page sends a complete record, the
        label row is written in the same step. A version not newer than the stored one is
        ignored, so a late or repeated write can never undo a newer one.
        Returns (http_status, response dict)."""
        name, v, draft, rec = body.get("name"), body.get("v"), body.get("draft"), body.get("record")
        order = self.names(pas)
        if name not in order:
            return 400, {"errors": ["name is not in this pass"]}
        if not isinstance(v, int) or isinstance(v, bool) or not isinstance(draft, dict) or not (rec is None or isinstance(rec, dict)):
            return 400, {"errors": ["needs v (integer), draft (object) and record (object or null)"]}
        method = PASSES[pas]
        with self.lock:
            cur = self.drafts(pas)
            held = int(cur.get(name, {}).get("_v") or 0)
            if v <= held:
                return 200, {"stale": True}
            cur[name] = {k: str(x)[:2000] for k, x in draft.items() if k in DRAFT_KEYS}
            cur[name]["_v"] = str(v)
            write_atomic(self.drafts_path(pas), json.dumps(cur, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
            if rec is None:
                return 200, {}
            if rec.get("name") != name:
                return 200, {"errors": ["record is for another name"]}
            rec = dict(rec, _method=method)
            errs = validate(rec, self.countries)
            if errs:
                return 200, {"errors": errs}
            row, changed = self._write_label(pas, rec, order[name])
        if changed:
            print(f"{datetime.datetime.now():%H:%M:%S} {pas} {name}: saved", flush=True)
        return 200, {"saved": row}

    def labels(self, pas):
        p = self.path(pas)
        if not os.path.exists(p):
            return {}
        return {r["name"]: r for r in csv.DictReader(open(p, encoding="utf-8"))}

    def _write_label(self, pas, rec, order):
        """Write one label row (caller holds the lock). Returns (row, whether a label changed)."""
        cols = label_cols(PASSES[pas])
        cur = self.labels(pas)
        row = {c: str(rec.get(c, "")).replace("\n", " ").strip() for c in cols}
        row["order"] = str(order)
        old = cur.get(rec["name"])
        same = old is not None and all(old.get(c, "") == row[c] for c in cols if c not in ("labelled_at", "seconds"))
        cur[rec["name"]] = row
        write_atomic(self.path(pas), csv_text(cols, sorted(cur.values(), key=lambda r: int(r["order"]))))
        return row, not same


PAGE = os.path.join(ROOT, "scripts", "reference_label.html")


def make_handler(store):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body, ctype="application/json; charset=utf-8"):
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def pas(self, q):
            p = (q.get("pass") or ["first"])[0]
            return p if p in PASSES else None

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            if u.path == "/":
                return self.send(200, open(PAGE, "rb").read(), "text/html; charset=utf-8")
            if u.path == "/api/state":
                p = self.pas(q)
                if not p:
                    return self.send(400, '{"error":"pass"}')
                return self.send(200, json.dumps({
                    "pass": p, "method": PASSES[p], "items": store.items(p), "labels": store.labels(p),
                    "drafts": store.drafts(p),
                    "languages": sorted(haiku_names.languages()), "countries": sorted(store.countries),
                    "regions": REGIONS,
                }, ensure_ascii=False))
            if u.path.startswith("/shots/"):
                name = urllib.parse.unquote(u.path[len("/shots/"):])
                f = os.path.join(store.raw or "", "shots", os.path.basename(name))
                if store.raw and os.path.isfile(f):
                    return self.send(200, open(f, "rb").read(), "image/jpeg")
            return self.send(404, '{"error":"not found"}')

        def do_POST(self):
            u = urllib.parse.urlparse(self.path)
            p = self.pas(urllib.parse.parse_qs(u.query))
            if u.path != "/api/answer" or not p:
                return self.send(404, '{"error":"not found"}')
            # Only this page may write: a JSON request from this server's own origin. A plain-text
            # POST from a live site opened during labelling needs no preflight, so it is refused.
            origin = self.headers.get("Origin", "")
            host = self.headers.get("Host", "")
            if (self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json"
                    or origin != f"http://{host}" or not re.fullmatch(r"(127\.0\.0\.1|localhost):\d+", host)):
                print(f"{datetime.datetime.now():%H:%M:%S} REFUSED write: origin {origin!r}, host {host!r}", flush=True)
                return self.send(403, '{"errors":["forbidden"]}')
            n = int(self.headers.get("Content-Length") or 0)
            try:
                rec = json.loads(self.rfile.read(n))
            except ValueError:
                return self.send(400, '{"errors":["not JSON"]}')
            if not isinstance(rec, dict):
                return self.send(400, '{"errors":["not a JSON object"]}')
            code, out = store.answer(p, rec)
            if out.get("errors"):
                print(f"{datetime.datetime.now():%H:%M:%S} {p} {rec.get('name', '?')}: kept as draft, not saved: "
                      + "; ".join(out["errors"]), flush=True)
            return self.send(code, json.dumps(out, ensure_ascii=False))
    return H


def cmd_serve(a):
    raw = a.raw_dir or default_raw_dir()
    if not raw:
        print("warning: no homepage fetch stored yet; the page shows names only")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(Store(raw)))
    print(f"labelling page: http://127.0.0.1:{a.port}/  (second look: /?pass=second); Ctrl-C stops", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draw"); d.add_argument("--seed", type=int, default=20261124); d.add_argument("--out-dir", default=OUT_DIR)
    c = sub.add_parser("check"); c.add_argument("--out-dir", default=OUT_DIR)
    ag = sub.add_parser("agree"); ag.add_argument("--out-dir", default=OUT_DIR)
    fi = sub.add_parser("final"); fi.add_argument("--out-dir", default=OUT_DIR)
    f = sub.add_parser("fetch"); f.add_argument("--raw-dir"); f.add_argument("--no-shots", action="store_true")
    f.add_argument("--workers", type=int, default=12); f.add_argument("--shot-workers", type=int, default=4)
    f.add_argument("--refetch-blocked", action="store_true", help="refetch stored failures the local DNS filter caused")
    dt = sub.add_parser("details"); dt.add_argument("--raw-dir"); dt.add_argument("--workers", type=int, default=12)
    tr = sub.add_parser("translate"); tr.add_argument("--raw-dir"); tr.add_argument("--workers", type=int, default=8)
    m = sub.add_parser("manifest"); m.add_argument("--raw-dir")
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8765); s.add_argument("--raw-dir")
    a = ap.parse_args(argv)
    {"draw": cmd_draw, "check": cmd_check, "agree": cmd_agree, "final": cmd_final, "fetch": cmd_fetch, "details": cmd_details, "translate": cmd_translate, "manifest": cmd_manifest, "serve": cmd_serve}[a.cmd](a)


if __name__ == "__main__":
    main()
