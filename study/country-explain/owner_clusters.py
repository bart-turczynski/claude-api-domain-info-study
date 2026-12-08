#!/usr/bin/env python3
"""Post hoc: how far single owners carry the country, EU, category and opt-out ratios.

usage: python3 owner_clusters.py <repo with data/> <work> > owner_clusters.out

<work> holds pername.csv (pername.R), as for eu_news.py. An outside review of the paper (2026-12-07)
noted that its category and country intervals treat the names of one owner as independent. This gives
the same observed over expected ratios with intervals from resamples of whole owners. Expected refusals
are the whole list's rate in each news-like x rank-band cell, held fixed. Nothing is modelled or pooled.

Owners are the families of the deal comparison (scripts/deal_comparison.py): names linked by the deal
and lawsuit records, a shared Wikidata parent or a shared brand name; any other name is its own owner.
Brand names can join unrelated companies, so every interval is also given without them (low2, high2).
`first` and `second` are the refused names of the two owners with the most, without the brand links, and
`rest` is the ratio of the names that are left without these two. A group with no refusal has no interval.

The links are much denser for owners with a deal or a lawsuit, whose portfolios were mapped by hand, so
intervals are not comparable across countries: an owner that is not linked counts as many. Poland has no
refused name in those records. Its last table therefore adds three media groups that the coding of the
refused EU names (eu-owner-record.csv) or Wikidata's owner and parent statements name: Ringier Axel Springer
Polska, Eurozet and Agora. The coding covers refused names only, so allowed names of these groups can be
missing; the table shows how far the result depends on them, not a corrected interval.

The Common Crawl rows take ledger entries dated on or before 2026-11-11, the day before the run.
Only aggregates are printed; no name.
"""
import collections
import csv
import glob
import json
import os
import random
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
import deal_comparison as dc  # noqa: E402
import ut1_categories as ut  # noqa: E402

RESAMPLES, SEED = 2000, 20261207
COUNTRIES = (("fr", "France"), ("de", "Germany"), ("es", "Spain"), ("gb", "UK"), ("pl", "Poland"),
             ("us", "US"), ("cn", "China"), ("ru", "Russia"))
CATEGORIES = ("press", "warez", "vpn", "redirector", "adult", "gambling", "phishing", "malware")
ASSIGNMENTS = (("A", "country-code ending"), ("B", "Wikidata headquarters or country"), ("C", "CrUX audience"))

# Poland's media groups: the owner's name in eu-owner-record.csv, and Wikidata items. Onet (Q495943) is run
# by Ringier Axel Springer Polska (its row in the record).
GROUPS = (("Ringier Axel Springer Polska", ("Q2153892", "Q495943")), ("Eurozet", ("Q9256393",)),
          ("Agora", ("Q395389",)))


def band(rank):
    return 0 if rank <= 1000 else 1 if rank <= 10000 else 2 if rank <= 50000 else 3


def owners(group, key):
    """owner -> [refused, expected] over the rows of a group."""
    out = collections.defaultdict(lambda: [0, 0.0])
    for r in group:
        o = out[r[key]]
        o[0] += r["refused"]
        o[1] += r["exp"]
    return out


def interval(group, key, resamples=RESAMPLES, seed=SEED):
    """95% percentile interval of O/E over resamples of whole owners, or None without a refusal."""
    v = [o for _, o in sorted(owners(group, key).items())]
    if not any(x for x, _ in v):
        return None
    rnd = random.Random(seed)
    sims = []
    for _ in range(resamples):
        s = rnd.choices(v, k=len(v))
        sims.append(sum(x for x, _ in s) / sum(e for _, e in s))
    return dc.interval(sims)


def summary(group, resamples=RESAMPLES):
    o, e = sum(r["refused"] for r in group), sum(r["exp"] for r in group)
    by = owners(group, "narrow")
    top = sorted(by, key=lambda k: (-by[k][0], k))[:2]
    left = [r for r in group if r["narrow"] not in top]
    rest_e = sum(r["exp"] for r in left)
    return {"names": len(group), "refused": o, "expected": e, "oe": o / e,
            "wide": interval(group, "wide", resamples), "narrow": interval(group, "narrow", resamples),
            "top": [by[k][0] for k in top] + [0] * (2 - len(top)),
            "rest": sum(r["refused"] for r in left) / rest_e if rest_e else None}


def stated_owners(folder):
    """item -> the items its owner (P127) and parent (P749) statements name, deprecated ones left out."""
    out = collections.defaultdict(set)
    for path in sorted(glob.glob(os.path.join(folder, "owners-*.json"))):
        with open(path, encoding="utf-8") as f:
            for b in json.load(f)["results"]["bindings"]:
                if "v" in b and not b.get("rank", {}).get("value", "").endswith("DeprecatedRank"):
                    out[b["item"]["value"].rsplit("/", 1)[-1]].add(b["v"]["value"].rsplit("/", 1)[-1])
    return out


def media_group(record, items, owners):
    """The media group of a name, from its row of the record (or None) and its Wikidata items."""
    linked = set(items).union(*(owners.get(q, ()) for q in items))
    for group, qids in GROUPS:
        if record and record["final_mark"] == "tied" and group in record["owner"] or linked & set(qids):
            return group
    return None


def header(title):
    print(f"\n===== {title}")
    print(f"  {'group':<22}{'names':>7}{'refused':>9}{'expected':>10}{'O/E':>7}{'low':>7}{'high':>7}"
          f"{'low2':>7}{'high2':>7}{'first':>7}{'second':>8}{'rest':>7}")


def line(label, group):
    s = summary(group)
    cells = [f"{x:>7.2f}" for iv in (s["wide"], s["narrow"]) for x in (iv or ())] if s["wide"] else [f"{'-':>7}"] * 4
    rest = f"{s['rest']:>7.2f}" if s["rest"] is not None else f"{'-':>7}"
    print(f"  {label:<22}{s['names']:>7}{s['refused']:>9}{s['expected']:>10.1f}{s['oe']:>7.2f}{''.join(cells)}"
          f"{s['top'][0]:>7}{s['top'][1]:>8}{rest}")


def main(repo, work):
    data = os.path.join(repo, "data")
    dc.verify(data)
    ctx, extra = dc.load(data, full=True)
    narrow = dc.build_families(ctx.links, ("D", "C", "W"))
    with open(os.path.join(work, "pername.csv"), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 100000
    cell = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        r["refused"] = int(r["can_fetch"] == "false")
        r["news"] = r["name"] in extra["news"]
        r["cell"] = (r["news"], band(int(r["rank"])))
        cell[r["cell"]][0] += r["refused"]
        cell[r["cell"]][1] += 1
        r["wide"], r["narrow"] = dc.fam_of(ctx.fam, r["name"]), dc.fam_of(narrow, r["name"])
    for r in rows:
        r["exp"] = cell[r["cell"]][0] / cell[r["cell"]][1]
    print("Observed over expected refusals, with intervals from resamples of whole owners")
    with open(os.path.join(HERE, "countries.csv"), encoding="utf-8", newline="") as f:
        eu = collections.defaultdict(set)
        for c in csv.DictReader(f):
            if c["eu"] == "1":
                eu[c["assignment"]].add(c["code"])
    for a, title in ASSIGNMENTS:
        header(f"Assignment {a} ({title})")
        for code, label in COUNTRIES:
            line(label, [r for r in rows if r[a] == code])
        for code, label in COUNTRIES:
            line(f"{label}, news-like", [r for r in rows if r[a] == code and r["news"]])
        line("EU, news-like", [r for r in rows if r[a] in eu[a] and r["news"]])
        line("EU, other", [r for r in rows if r[a] in eu[a] and not r["news"]])
        line("non-EU, news-like", [r for r in rows if r[a] and r[a] not in eu[a] and r["news"]])
        line("non-EU, other", [r for r in rows if r[a] and r[a] not in eu[a] and not r["news"]])

    header("UT1 categories (roots)")
    cats, _, _ = ut.read_archive(os.path.join(data, "raw", "ut1-20261204", "blacklists.tar.gz"))
    psl = ut.load_psl_full(os.path.join(data, "raw", "psl-20261113"))[0]
    names = {r["name"] for r in rows}
    for cat in CATEGORIES:
        kinds, _, _ = ut.memberships(ut.parse_entries(cats[cat]["domains"])[0], names, psl)
        line(cat, [r for r in rows if kinds.get(r["name"]) == "root"])

    header("Common Crawl opt-outs (by 2026-11-11)")
    opted = [r for r in rows if r["name"] in ctx.optout]
    line("opted out", opted)
    line("opted out, news-like", [r for r in opted if r["news"]])
    line("opted out, other", [r for r in opted if not r["news"]])

    with open(os.path.join(HERE, "eu-owner-record.csv"), encoding="utf-8", newline="") as f:
        record = {r["name"]: r for r in csv.DictReader(f)}
    with open(os.path.join(data, "derived", "owner-families.csv"), encoding="utf-8", newline="") as f:
        items = {r["domain"]: [q for q in r["wd_qids"].split(";") if q] for r in csv.DictReader(f)}
    owned = stated_owners(os.path.join(data, "raw", "wikidata-owners-20261113"))
    header("Poland with three media groups")
    for a, _ in ASSIGNMENTS:
        polish = []
        for r in (r for r in rows if r[a] == "pl"):
            g = media_group(record.get(r["name"]), items.get(r["name"], []), owned)
            polish.append(dict(r, group=g, wide=g or r["wide"], narrow=g or r["narrow"]))
        line(f"{a}, all", polish)
        line(f"{a}, groups", [r for r in polish if r["group"]])
        line(f"{a}, without groups", [r for r in polish if not r["group"]])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
