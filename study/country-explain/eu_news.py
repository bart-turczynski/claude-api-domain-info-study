"""The EU lift inside and outside news, from counts and expected rates only (claim
W15). No model: observed refusals against expected ones, nothing else.
Usage: python3 -I study/country-explain/eu_news.py <work> > study/country-explain/eu_news.out
<work> holds pername.csv (pername.R) and probe/news_sets.json (sha256 c8ffa9a9...). EU membership
comes from the committed countries.csv next to this script.

Expected refusals use the same frozen rates as eu_prep.py and scripts/country_pooling.R: the
whole list's refusal rate (all 100,000 names, the reference sample included) in each news-like x
rank-band cell. Observed counts cover every name: since the final numbers pass
the baseline is 1 by construction. With --blind they leave out the 400 reference-sample names, as
the runs made while labelling ran did; the sample holds 150 refused of 400 names, so leaving it
out removes more observed refusals than expected ones and the baseline falls below 1. The
"baseline" rows give the O/E of every kept name, news-like and other; read each group against
them.
Only aggregates are printed; no name.
"""
import collections, csv, glob, json, os, sys

# Since the final numbers pass every name counts. --blind leaves out the
# reference-sample names (study/reference/labelling-*.csv), as the runs made while labelling ran.
BLIND = "--blind" in sys.argv
W = [a for a in sys.argv[1:] if a != "--blind"][0]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
hidden = set()
if BLIND:
    for f in glob.glob(f"{ROOT}/study/reference/labelling-*.csv"):
        hidden |= {r["name"] for r in csv.DictReader(open(f))}
    assert len(hidden) >= 400, f"only {len(hidden)} reference-sample names found under {ROOT}"

ns = json.load(open(f"{W}/probe/news_sets.json"))
news = set(ns["wdnews"]) | set(ns["cnews"])
rows = list(csv.DictReader(open(f"{W}/pername.csv")))
assert len(rows) == 100000
for r in rows:
    r["refused"] = r["can_fetch"] == "false"
    r["news"] = r["name"] in news
    rk = int(r["rank"])
    r["band"] = 0 if rk <= 1000 else 1 if rk <= 10000 else 2 if rk <= 50000 else 3

cell = collections.defaultdict(lambda: [0, 0])
for r in rows:
    c = cell[(r["news"], r["band"])]; c[0] += r["refused"]; c[1] += 1
rate = {k: v[0] / v[1] for k, v in cell.items()}
for r in rows:
    r["exp"] = rate[(r["news"], r["band"])]

eu = {a: {c["code"] for c in csv.DictReader(open(f"{HERE}/countries.csv"))
          if c["assignment"] == a and c["eu"] == "1"} for a in "ABC"}
vis = [r for r in rows if r["name"] not in hidden]
print(f"names kept {len(vis)} (reference sample left out: {len(rows) - len(vis)}); "
      f"refused kept {sum(r['refused'] for r in vis)}")
print("expected: whole-list rate per news-like x rank-band cell; read O/E against the baseline rows")


def line(label, group):
    o = sum(r["refused"] for r in group); e = sum(r["exp"] for r in group)
    oe = f"{o / e:6.2f}" if e else "   nan"
    print(f"  {label:<30} {len(group):>7} {o:>8} {e:>9.1f} {oe} {o - e:>7.1f}")


print(f"\n===== Baseline: every kept name, with or without a country")
print(f"  {'group':<30} {'names':>7} {'refused':>8} {'expected':>9} {'   O/E'} {'excess':>7}")
line("all kept, news-like", [r for r in vis if r["news"]])
line("all kept, other", [r for r in vis if not r["news"]])
line("all kept", vis)

for a, title in [("A", "country-code ending"), ("B", "Wikidata headquarters or country"),
                 ("C", "CrUX audience")]:
    print(f"\n===== Assignment {a} ({title}): names with a country only")
    print(f"  {'group':<30} {'names':>7} {'refused':>8} {'expected':>9} {'   O/E'} {'excess':>7}")
    assigned = [r for r in vis if r[a]]
    for is_news, kind in [(True, "news-like"), (False, "other")]:
        g = [r for r in assigned if r["news"] == is_news]
        line(f"EU, {kind}", [r for r in g if r[a] in eu[a]])
        line(f"non-EU, {kind}", [r for r in g if r[a] not in eu[a]])
    line("EU, all", [r for r in assigned if r[a] in eu[a]])
    line("non-EU, all", [r for r in assigned if r[a] not in eu[a]])

    print(f"  [{a}] EU news-like by member state (states with < 3 refusals pooled)")
    by = collections.defaultdict(list)
    for r in assigned:
        if r["news"] and r[a] in eu[a]:
            by[r[a]].append(r)
    small = [k for k, v in by.items() if sum(x["refused"] for x in v) < 3]
    for k in small:
        by["other EU"] += by.pop(k)
    res = sorted(by.items(), key=lambda kv: -(sum(x["refused"] for x in kv[1]) - sum(x["exp"] for x in kv[1])))
    for k, g in res:
        line(f"  {k}", g)
