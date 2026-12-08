"""Per-domain audience features from the stored CrUX country result.

Usage:
  python3 -I scripts/crux_features.py features
      data/raw/crux-country-202610/crux_country.csv.gz + the Tranco list
      -> data/derived/crux-features.csv (one row per Tranco name)
  python3 -I scripts/crux_features.py audience [answers.tsv]
      can_fetch rate per audience country under the rule in
      study/audience-rule.md -> study/audience-by-country.csv, and the
      none/broad/narrow totals -> study/audience-groups.csv
  python3 -I scripts/crux_features.py join [answers.tsv]
      can_fetch rate by CrUX shape, from a domain_info answers.tsv
      (default data/raw/domaininfo-tranco-PY2NJ/answers.tsv); the last final
      answer per name counts. Prints counts only, writes nothing.

audience_class, audience_countries  the audience rule v1 (study/audience-rule.md):
  none (absent), narrow (<= 3 best-bucket countries: those countries), broad.

Features are descriptive, not a verdict. CrUX country lists give, per
origin and country, a popularity-rank bucket (1000, 5000, ..., 5000000).
  n_countries   countries whose list holds the name
  best_bucket   smallest bucket in any country (empty: absent from CrUX)
  best_countries  countries (ISO, lowercase, ';'-joined, first 10 only) at best_bucket
  n_best        how many countries share best_bucket
  n_top5k       countries where the name is within the 5,000 bucket
The rule that turns these into an audience label is NOT fixed here: a global
US site reaches the 1,000 bucket in small countries, so "country with the
best bucket" is unsafe on its own (see study/README.md, "Audience rule: open").
"""
import collections, csv, gzip, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRUX = os.path.join(ROOT, "data/raw/crux-country-202610/crux_country.csv.gz")
TRANCO = os.path.join(ROOT, "inputs/tranco/tranco_PY2NJ-top100k.csv")
OUT = os.path.join(ROOT, "data/derived/crux-features.csv")
COLS = ["rank", "domain", "n_countries", "best_bucket", "n_best", "best_countries", "n_top5k",
        "audience_class", "audience_countries"]
NARROW_MAX = 3  # audience rule v1: at most this many best-bucket countries
IDX = {c: i for i, c in enumerate(COLS)}
AUD_OUT = os.path.join(ROOT, "study/audience-by-country.csv")
AUD_GROUPS_OUT = os.path.join(ROOT, "study/audience-groups.csv")


def features():
    per = collections.defaultdict(dict)
    with gzip.open(CRUX, "rt", newline="") as f:
        for r in csv.DictReader(f):
            per[r["domain"]][r["country_code"]] = int(r["best_rank"])
    rows = []
    with open(TRANCO, newline="") as f:
        for rank, name in csv.reader(f):
            d = per.get(name)
            if not d:
                rows.append([rank, name, 0, "", 0, "", 0, "none", ""])
                continue
            b = min(d.values())
            top = sorted(c for c, v in d.items() if v == b)
            narrow = len(top) <= NARROW_MAX
            rows.append([rank, name, len(d), b, len(top), ";".join(top[:10]),
                         sum(1 for v in d.values() if v <= 5000),
                         "narrow" if narrow else "broad", ";".join(top) if narrow else ""])
    return rows


def shape(row):
    n = int(row[2])
    if n == 0:
        return "absent"
    return "1" if n == 1 else "2-3" if n <= 3 else "4-10" if n <= 10 else "11-30" if n <= 30 else "31-80" if n <= 80 else "81+"


def load_answers(path):
    last = {}
    with open(path, newline="") as f:
        # answers.tsv is not CSV-quoted (the R writer escapes only backslash, tab, CR, LF).
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if None in r or None in r.values():  # torn line: the R reader drops it too
                continue
            if r["final"] == "TRUE" and r["can_fetch"] in ("TRUE", "FALSE"):
                last[r["name"]] = r["can_fetch"] == "TRUE"
    return last


def audience(rows, last):
    """Per audience country: names and can_fetch-false names; plus group totals."""
    per = collections.defaultdict(lambda: [0, 0])
    groups = collections.defaultdict(lambda: [0, 0])
    wide = [0, 0]  # narrow names present in more than 30 countries
    for r in rows:
        if r[IDX["domain"]] not in last:
            continue
        blocked = not last[r[IDX["domain"]]]
        cls = r[IDX["audience_class"]]
        g = groups[cls]
        g[0] += 1
        g[1] += blocked
        if cls == "narrow":
            for c in r[IDX["audience_countries"]].split(";"):
                per[c][0] += 1
                per[c][1] += blocked
            if int(r[IDX["n_countries"]]) > 30:
                wide[0] += 1
                wide[1] += blocked
    return per, groups, wide


def main(argv):
    if not argv or argv[0] not in ("features", "join", "audience"):
        sys.exit(__doc__)
    rows = features()
    if argv[0] == "features":
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(COLS)
            w.writerows(rows)
        print(f"wrote {OUT}: {len(rows)} rows, {sum(1 for r in rows if r[2])} with CrUX data")
        return
    path = argv[1] if len(argv) > 1 else os.path.join(ROOT, "data/raw/domaininfo-tranco-PY2NJ/answers.tsv")
    last = load_answers(path)
    if argv[0] == "audience":
        per, groups, wide = audience(rows, last)
        with open(AUD_OUT, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["audience_country", "names", "can_fetch_false", "share_false", "small_cell"])
            for c, (n, fl) in sorted(per.items(), key=lambda kv: -kv[1][0]):
                w.writerow([c, n, fl, f"{fl / n:.4f}", "yes" if n < 20 else ""])
        print(f"wrote {AUD_OUT}: {len(per)} audience countries")
        total = sum(g[0] for g in groups.values())
        with open(AUD_GROUPS_OUT, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["group", "names", "can_fetch_false", "share_false"])
            for k in ("narrow", "broad", "none"):
                n, fl = groups[k]
                w.writerow([k, n, fl, f"{fl / n:.4f}" if n else ""])
                print(f"{k:>7} | {n:6} | {fl:5} false | {100 * fl / n if n else 0:.2f}%")
            w.writerow(["narrow_in_more_than_30_countries", wide[0], wide[1], f"{wide[1] / wide[0]:.4f}" if wide[0] else ""])
            w.writerow(["total", total, sum(g[1] for g in groups.values()), ""])
        print(f"wrote {AUD_GROUPS_OUT}")
        print(f"total {total} of {len(rows)} names; narrow names in >30 CrUX countries: {wide[0]} ({wide[1]} false)")
        if total != len(rows):
            print("PARTIAL RUN: the groups do not sum to the whole list; do not read the shares as final.")
        return
    tab = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        if r[1] in last:
            t = tab[shape(r)]
            t[0] += 1
            t[1] += not last[r[1]]
    ranks = sorted(int(r[0]) for r in rows if r[1] in last)
    print(f"{len(last)} names with a final answer in {path} (ranks {ranks[0]}-{ranks[-1]})" if ranks else "no final answers")
    if ranks and len(ranks) < len(rows):
        print("PARTIAL RUN: rank and number of countries are correlated; do not read the shares as final.")
    print("countries in CrUX | names | can_fetch false | share")
    for k in ["absent", "1", "2-3", "4-10", "11-30", "31-80", "81+"]:
        n, fl = tab[k]
        print(f"{k:>17} | {n:6} | {fl:6} | {100 * fl / n if n else 0:.2f}%")


if __name__ == "__main__":
    main(sys.argv[1:])
