"""One-off checks of 2026-12-03: the Common Crawl opt-out ledger and the publisher-AI deals table
against can_fetch. Usage: python3 -I study/country-explain/ledger_deals.py <work> <ledger.csv> <deals.csv>
<work> holds pername.csv (pername.R) and probe/news_sets.json. With --blind, reference-sample names are left out."""
import csv, json, sys, re, glob, collections
# Since the final numbers pass every name counts. --blind leaves out the
# reference-sample names (study/reference/labelling-*.csv), as the runs made while labelling ran.
BLIND = "--blind" in sys.argv
W, LEDGER, DEALS = [a for a in sys.argv[1:] if a != "--blind"][:3]
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
hidden = set()
if BLIND:
    for f in glob.glob(f"{ROOT}/study/reference/labelling-*.csv"):
        hidden |= {r["name"] for r in csv.DictReader(open(f))}
    assert len(hidden) >= 400, f"only {len(hidden)} reference-sample names found under {ROOT}"
ns = json.load(open(f"{W}/probe/news_sets.json")); news = set(ns["wdnews"]) | set(ns["cnews"])
rows = {r["name"]: r for r in csv.DictReader(open(f"{W}/pername.csv")) if r["name"] not in hidden}
ref = lambda s: sum(rows[n]["can_fetch"] == "false" for n in s)
dom = {}
for req, date, lst in list(csv.reader(open(LEDGER)))[3:]:
    for t in re.split(r"[\s,;]+", lst):
        t = re.sub(r"^www\.", "", re.sub(r"^https?://", "", t.strip().lower()).split("/")[0])
        if t in rows: dom.setdefault(t, req)
print("Ledger names in the 100k" + (" (reference sample left out):" if BLIND else ":"), len(dom))
for lab, sel in [("all", lambda n: True), ("news-like", lambda n: n in news), ("not news-like", lambda n: n not in news)]:
    a = [n for n in rows if sel(n)]; i = [n for n in a if n in dom]; o = [n for n in a if n not in dom]
    print(f"  {lab:<14} in ledger {ref(i)}/{len(i)} ({100*ref(i)/len(i):.1f}%), not {ref(o)}/{len(o)} ({100*ref(o)/len(o):.2f}%)")
by = collections.defaultdict(list)
for n, r in dom.items(): by[r].append(n)
for r, ns_ in sorted(by.items(), key=lambda x: -len(x[1]))[:14]: print(f"  {r[:50]:<50} {ref(ns_)}/{len(ns_)}")
band = lambda rk: 0 if rk <= 1000 else 1 if rk <= 10000 else 2 if rk <= 50000 else 3
# Expected = refusal rate of the name's rank band within its own class (news-like or not), so a
# non-news name (a forum, a lyrics site) is not held to the news-like rate.
bb = collections.defaultdict(lambda: [0, 0])
for n, r in rows.items():
    k = (n in news, band(int(r["rank"]))); bb[k][0] += r["can_fetch"] == "false"; bb[k][1] += 1
base = {k: v[0] / v[1] for k, v in bb.items()}
print("\nRefusal by class and rank band:", {f"{'news' if k[0] else 'other'}{k[1]}": f"{100*x:.1f}%" for k, x in sorted(base.items())})
exp_ = lambda d: base[(d in news, band(int(rows[d]["rank"])))]
deals = collections.defaultdict(set)
for d in csv.DictReader(open(DEALS)):
    deals[(d["ai_company"], d["kind"])] |= {x.strip().lower() for x in d["main_domains"].split(";") if x.strip()}
def oe(s):
    s = [d for d in s if d in rows]; e = sum(exp_(d) for d in s)
    return f"{len(s):>4} names {ref(s):>4} refused, expected {e:5.1f}, O/E {ref(s)/e if e else float('nan'):.2f}"
for k in sorted(deals): print(f"  {k[0]+' / '+k[1]:<28}", oe(deals[k]))
nonA = {k: v for k, v in deals.items() if k[1] in ("license", "partnership") and k[0] != "Anthropic"}
anyd = set().union(*nonA.values())
print("  any non-Anthropic deal      ", oe(anyd))
# The partner rows overlap (a large group licenses to several AI firms), so "same lift whoever the
# partner" could be one set of names counted many times. Names with exactly one non-Anthropic partner:
partners = collections.defaultdict(set)
for k, v in nonA.items():
    for x in v: partners[x].add(k[0])
print("\nNames with exactly one non-Anthropic partner, by partner:")
for co in sorted({k[0] for k in nonA}):
    s = {x for x, ps in partners.items() if ps == {co}}
    if s & set(rows): print(f"  {co:<28}", oe(s))
print("  one partner, any            ", oe({x for x, ps in partners.items() if len(ps) == 1}))
print("  two or more partners        ", oe({x for x, ps in partners.items() if len(ps) >= 2}))
