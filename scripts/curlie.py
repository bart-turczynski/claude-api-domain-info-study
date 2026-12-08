"""Curlie directory dump joined to the Tranco list.

The route is study/external-sources.md, "Curlie"; the matching rule and its
helpers come from scripts/external_sources.py (imported, not changed).

Usage (stdlib only, run with python3 -I; every path has a repo-relative default):
  python3 -I scripts/curlie.py manifest [--raw-dir data/raw/curlie-YYYYMMDD] [--out ...]
      -> data/raw/curlie-YYYYMMDD.sha256 (sha256sum format, paths relative to data/raw)
  python3 -I scripts/curlie.py columns [--raw-dir ...] [--manifest ...] [--tranco ...] [--out ...]
      -> data/derived/curlie-columns.csv, one row per Tranco name:
         cl_match_kind (root/path/subdomain/empty), cl_catids, cl_n_cats, cl_cats;
         data/derived/curlie-columns.json, the raw dump it came from and the parse counts;
         data/derived/curlie.sha256, the hash of both
  python3 -I scripts/curlie.py coverage [--columns ...] [--raw-dir ...] [--manifest ...] [--out ...]
      -> study/external-coverage.csv: the curlie rows (one per rank band and
         'all') replaced, other sources' rows kept
  python3 -I scripts/curlie.py rebuild [--raw-dir ...] (columns, then coverage)
--raw-dir defaults to the latest data/raw/curlie-YYYYMMDD/; --manifest defaults to
data/raw/<raw dir name>.sha256 in this repository, wherever the raw dir lives.
"""
import csv, json, os, re, sys, tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I leaves it off
import external_sources as es  # noqa: E402
from external_sources import RunError  # noqa: E402

ROOT = es.ROOT
RAW_PREFIX = os.path.join(ROOT, "data/raw/curlie-")
ARCHIVE = "curlie-rdf-all.tar.gz"
COLUMNS_OUT = os.path.join(ROOT, "data/derived/curlie-columns.csv")
DERIVED_MANIFEST = os.path.join(ROOT, "data/derived/curlie.sha256")
COVERAGE_OUT = os.path.join(ROOT, "study/external-coverage.csv")
SOURCE = "curlie"
CL_COLS = ["rank", "domain", "cl_match_kind", "cl_catids", "cl_n_cats", "cl_cats"]
SITE_FIELDS = 4       # URL, title, description, category id
CATEGORY_FIELDS = 6   # id, full path, entries, description, two geo fields
MAX_CELL = 1 << 30    # csv field size limit while reading the columns back
RUN_NAME = re.compile(r"^curlie-(\d{4})(\d{2})(\d{2})$")
STAT_KEYS = ("site_rows", "category_rows", "empty_lines", "bad_utf8_lines", "bad_site_rows",
             "bad_category_rows", "bad_host", "unmatched", "matched_rows", "unknown_catid",
             "semicolon_paths")


def run_of(raw_dir):
    """Raw dir -> (source_version, run_date), from its name alone."""
    name = os.path.basename(os.path.normpath(raw_dir))
    m = RUN_NAME.match(name)
    if not m:
        raise RunError(f"{raw_dir}: not a curlie-YYYYMMDD directory")
    return name, "-".join(m.groups())


def manifest_for(raw_dir):
    return os.path.join(ROOT, "data/raw", run_of(raw_dir)[0] + ".sha256")


def check_raw(raw_dir, manifest_path):
    """The archive's sha256, checked against the committed manifest line for it."""
    name = run_of(raw_dir)[0]
    rel = f"{name}/{ARCHIVE}"
    listed = {}
    try:
        with open(manifest_path, encoding="utf-8") as f:
            for line in f:
                digest, sep, path = line.rstrip("\n").partition("  ")
                if sep:
                    listed[path] = digest
    except FileNotFoundError:
        raise RunError(f"{manifest_path} missing: run manifest first, and commit it") from None
    if rel not in listed:
        raise RunError(f"{manifest_path} does not list {rel}")
    path = os.path.join(raw_dir, ARCHIVE)
    if not os.path.exists(path):
        raise RunError(f"{path} missing")
    digest = es.sha256(path)
    if digest != listed[rel]:
        raise RunError(f"{path}: sha256 {digest} differs from {manifest_path}")
    return digest


def provenance(raw_dir, manifest_path):
    return {"source": SOURCE, "raw_run": run_of(raw_dir)[0], "archive": ARCHIVE,
            "archive_sha256": check_raw(raw_dir, manifest_path)}


def member_kind(name):
    if name.endswith("-s.tsv"):
        return "categories"
    if name.endswith("-c.tsv"):
        return "sites"
    return "other"


def lines_of(f, stats):
    """Strict UTF-8 lines of a member, without the line end; failures counted, skipped."""
    for raw in f:
        raw = raw.rstrip(b"\n").rstrip(b"\r")
        if not raw:
            stats["empty_lines"] += 1
            continue
        try:
            yield raw.decode("utf-8")
        except UnicodeDecodeError:
            stats["bad_utf8_lines"] += 1


def read_dump(archive_path, names):
    """Archive -> (found, cats, stats, members).

    found: tranco name -> match kind -> set of category ids of the sites matched;
    cats: category id -> full path. Sites are matched as they stream past, so only
    matched rows are held, whatever order the members come in."""
    stats = dict.fromkeys(STAT_KEYS, 0)
    found, cats, members = {}, {}, []
    try:
        t = tarfile.open(archive_path, "r:gz")
    except (OSError, tarfile.TarError) as e:
        raise RunError(f"{archive_path}: not a readable tar.gz ({e})") from None
    with t:
        for m in t:
            if not m.isfile():
                continue
            kind = member_kind(m.name)
            members.append([m.name, kind])
            if kind == "other":
                continue
            f = t.extractfile(m)
            for line in lines_of(f, stats):
                p = line.split("\t")
                if kind == "categories":
                    if len(p) != CATEGORY_FIELDS or not p[0].isdigit() or not p[1]:
                        stats["bad_category_rows"] += 1
                        continue
                    stats["category_rows"] += 1
                    if cats.setdefault(p[0], p[1]) != p[1]:
                        raise RunError(f"{m.name}: category {p[0]} is both {cats[p[0]]!r} and {p[1]!r}")
                    continue
                if len(p) != SITE_FIELDS or not p[3].isdigit():
                    stats["bad_site_rows"] += 1
                    continue
                stats["site_rows"] += 1
                h = es.host_of(p[0])
                if h is None:
                    stats["bad_host"] += 1
                    continue
                hit = es.match_host(h[0], h[1], names)
                if hit is None:
                    stats["unmatched"] += 1
                    continue
                stats["matched_rows"] += 1
                found.setdefault(hit[0], {}).setdefault(hit[1], set()).add(p[3])
    if not any(k == "categories" for _, k in members) or not any(k == "sites" for _, k in members):
        raise RunError(f"{archive_path}: no *-s.tsv or no *-c.tsv member; not a Curlie dump")
    return found, cats, stats, members


def catid_key(c):
    return (len(c), c)  # digit strings: numeric order


def name_row(rank, name, kinds, cats, stats):
    """One CL_COLS row: the best kind present, and that kind's categories only."""
    if not kinds:
        return [rank, name, "", "", "", ""]
    kind = next(k for k in es.KINDS if k in kinds)
    ids = sorted(kinds[kind], key=catid_key)
    paths = []
    for c in ids:
        path = cats.get(c)
        if path is None:
            stats["unknown_catid"] += 1
            path = ""
        elif ";" in path:
            stats["semicolon_paths"] += 1
            path = path.replace(";", ",")
        paths.append(path)
    return [rank, name, kind, ";".join(ids), len(ids), ";".join(paths)]


def curlie_columns(raw_dir, tranco_path, manifest_path):
    """(rows, sidecar): one CL_COLS row per Tranco name, and the record of the run."""
    prov = provenance(raw_dir, manifest_path)
    tranco = es.load_tranco(tranco_path)
    found, cats, stats, members = read_dump(os.path.join(raw_dir, ARCHIVE), {n for _, n in tranco})
    rows = [name_row(rank, name, found.get(name), cats, stats) for rank, name in tranco]
    stats["categories"] = len(cats)
    sidecar = dict(prov, tranco_file=os.path.basename(tranco_path), tranco_sha256=es.sha256(tranco_path),
                   members=members, stats=stats)
    return rows, sidecar


def sidecar_path(columns_path):
    return os.path.splitext(columns_path)[0] + ".json"


def write_columns(columns_path, rows, sidecar, manifest_out):
    es.write_csv(columns_path, CL_COLS, rows)
    side = sidecar_path(columns_path)
    with open(side, "w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(sidecar, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    with open(manifest_out, "w", encoding="utf-8", newline="") as f:
        for p in (columns_path, side):
            f.write(f"{es.sha256(p)}  {os.path.relpath(p, os.path.dirname(os.path.abspath(manifest_out)))}\n")


def coverage(columns_path, raw_dir, manifest_path):
    """The curlie rows of the coverage table: every band, then 'all'. Version and date
    come from the raw dir's name; the columns file must come from that same dump."""
    side = sidecar_path(columns_path)
    try:
        with open(side, encoding="utf-8") as f:
            got = json.load(f)
    except FileNotFoundError:
        raise RunError(f"{side} missing: rerun columns, which records the raw dump") from None
    want = provenance(raw_dir, manifest_path)
    if {k: got.get(k) for k in want} != want:
        raise RunError(f"{columns_path} was made from {got.get('raw_run')} "
                       f"({got.get('archive_sha256')}), not from {raw_dir}; rerun columns")
    version, run_date = run_of(raw_dir)
    # a subdomain-heavy name (blogspot.com) has a cl_cats cell over csv's 128 KiB default
    old_limit = csv.field_size_limit(MAX_CELL)
    try:
        with open(columns_path, newline="", encoding="utf-8") as f:
            r = csv.reader(f)
            header = next(r, None)
            if header != CL_COLS:
                raise RunError(f"{columns_path}: header is {header}, expected {CL_COLS}")
            names = [(int(row[0]), row[2]) for row in r]
    finally:
        csv.field_size_limit(old_limit)
    out = []
    for band, lo, hi in es.BANDS + [("all", 1, float("inf"))]:
        kinds = [k for rank, k in names if lo <= rank <= hi]
        n = len(kinds)
        root = kinds.count("root")
        out.append([SOURCE, version, run_date, band, n, root, f"{root / n:.4f}" if n else "",
                    kinds.count("path"), kinds.count("subdomain")])
    return out


def manifest(raw_dir, out=None):
    """raw_dir.sha256: sha256sum lines for every file, paths relative to the raw dir's parent."""
    run_of(raw_dir)
    raw_dir = os.path.normpath(raw_dir)
    parent = os.path.dirname(raw_dir)
    out = out or manifest_for(raw_dir)
    files = []
    for d, _, fs in os.walk(raw_dir):
        files += [os.path.join(d, f) for f in fs if not f.endswith(".part") and f != ".DS_Store"]
    rel = sorted(os.path.relpath(p, parent) for p in files)
    if f"{os.path.basename(raw_dir)}/{ARCHIVE}" not in rel:
        raise RunError(f"{raw_dir}: {ARCHIVE} missing")
    with open(out, "w", newline="") as f:
        f.writelines(f"{es.sha256(os.path.join(parent, r))}  {r}\n" for r in rel)
    return out, len(rel)


def cmd_manifest(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    out, n = manifest(raw_dir, a.out)
    print(f"wrote {out}: {n} files")


def cmd_columns(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    rows, sidecar = curlie_columns(raw_dir, a.tranco, a.manifest or manifest_for(raw_dir))
    write_columns(a.out, rows, sidecar, a.derived_manifest)
    by = {k: sum(1 for r in rows if r[2] == k) for k in es.KINDS}
    print(f"wrote {a.out}, its .json and {a.derived_manifest}: {len(rows)} rows from {raw_dir}; "
          + ", ".join(f"{k} {v}" for k, v in by.items()) + "; "
          + ", ".join(f"{k} {v}" for k, v in sidecar["stats"].items()))


def cmd_coverage(a):
    raw_dir = a.raw_dir or es.latest_raw_dir(RAW_PREFIX)
    rows = coverage(a.columns, raw_dir, a.manifest or manifest_for(raw_dir))
    es.write_csv(a.out, es.COVERAGE_COLS, es.merge_coverage(a.out, rows, source=SOURCE))
    print(f"wrote {a.out}")
    for row in rows:
        print(f"{row[3]:>13} | {row[4]:6} names | root {row[5]:6} ({row[6] or '-'}) | path {row[7]} | subdomain {row[8]}")


def cmd_rebuild(a):
    cmd_columns(a)
    cmd_coverage(argparse_ns(a, columns=a.out, out=a.coverage_out))


def argparse_ns(a, **kw):
    import argparse
    return argparse.Namespace(**dict(vars(a), **kw))


def parser():
    import argparse
    p = argparse.ArgumentParser(prog="curlie.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    raw_help = "default: the latest data/raw/curlie-YYYYMMDD/"
    man_help = "default: data/raw/<raw dir name>.sha256 in this repository"
    c = sub.add_parser("manifest", help="raw dump -> data/raw/<run>.sha256")
    c.add_argument("--raw-dir", help=raw_help)
    c.add_argument("--out", help=man_help)
    c.set_defaults(func=cmd_manifest)
    for name, func, hlp in (("columns", cmd_columns, "raw dump -> one row per Tranco name"),
                            ("rebuild", cmd_rebuild, "columns, then coverage")):
        c = sub.add_parser(name, help=hlp)
        c.add_argument("--raw-dir", help=raw_help)
        c.add_argument("--manifest", help=man_help)
        c.add_argument("--tranco", default=es.TRANCO)
        c.add_argument("--out", default=COLUMNS_OUT, help="its sidecar goes next to it, as .json")
        c.add_argument("--derived-manifest", default=DERIVED_MANIFEST)
        if name == "rebuild":
            c.add_argument("--coverage-out", default=COVERAGE_OUT)
        c.set_defaults(func=func)
    c = sub.add_parser("coverage", help="per-name columns -> coverage by rank band")
    c.add_argument("--columns", default=COLUMNS_OUT)
    c.add_argument("--raw-dir", help="the dump the columns came from; " + raw_help)
    c.add_argument("--manifest", help=man_help)
    c.add_argument("--out", default=COVERAGE_OUT)
    c.set_defaults(func=cmd_coverage)
    return p


def main(argv):
    a = parser().parse_args(argv)
    try:
        a.func(a)
    except RunError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
