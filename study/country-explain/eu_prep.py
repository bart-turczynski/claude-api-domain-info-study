"""Inputs for prereg-eu-2026-12-03.md: the EU lift outside news.
Usage: python3 -I study/country-explain/eu_prep.py <work> <ledger.csv>
<work> holds pername.csv (pername.R), probe/news_sets.json and countries.csv (prep.py).
Writes <work>/eu/rows.csv (country rows for fit_eu.R) and prints the descriptive tables.
With --blind, reference-sample names are left out of every count and row, except the rows marked
view == "sec7", which rebuild section 7's input only to check the code (fit_eu.R prints
coefficients from them, never counts). Without it (the default since the final numbers pass)
every name counts and the "sec7" and "full" rows coincide."""
import collections, csv, glob, json, os, re, sys

csv.field_size_limit(1 << 24)  # Curlie category lists exceed the default

# Since the final numbers pass every name counts. --blind leaves out the
# reference-sample names (study/reference/labelling-*.csv), as the runs made while labelling ran.
BLIND = "--blind" in sys.argv
W, LEDGER = [a for a in sys.argv[1:] if a != "--blind"][:2]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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

# Frozen expected rates: full list (all 100k names), news-like x rank band, as scripts/country_pooling.R.
cell = collections.defaultdict(lambda: [0, 0])
for r in rows:
    c = cell[(r["news"], r["band"])]; c[0] += r["refused"]; c[1] += 1
rate = {k: v[0] / v[1] for k, v in cell.items()}
for r in rows:
    r["exp"] = rate[(r["news"], r["band"])]

# Press family, outcome-blind: the name's Wikidata or label family (families above 50 names
# dissolved) holds a news-like name anywhere in the 100k.
fl = lambda r: r["family_label"] if r["family_label"] and int(r["n_label"] or 0) <= 50 else ""
fw = lambda r: r["family_wd"] if r["family_wd"] and int(r["n_wd"] or 0) <= 50 else ""
nl = {fl(r) for r in rows if r["news"]} - {""}
nw = {fw(r) for r in rows if r["news"]} - {""}
for r in rows:
    r["press"] = (not r["news"]) and (fl(r) in nl or fw(r) in nw)

eu = {a: {c["code"] for c in csv.DictReader(open(f"{W}/countries.csv")) if c["assignment"] == a and c["eu"] == "1"}
      for a in "ABC"}

# Country rows for the fits.
os.makedirs(f"{W}/eu", exist_ok=True)
out = []
for view, keep in [("sec7", lambda r: True),
                   ("full", lambda r: r["name"] not in hidden),
                   ("retained", lambda r: r["name"] not in hidden and not r["press"])]:
    for a in "ABC":
        agg = collections.defaultdict(lambda: [0, 0.0])
        for r in rows:
            if r[a] and keep(r):
                g = agg[(r[a], int(r["news"]))]; g[0] += r["refused"]; g[1] += r["exp"]
        out += [dict(view=view, assignment=a, code=k[0], news=k[1], y=v[0], e=v[1]) for k, v in agg.items()]
with open(f"{W}/eu/rows.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["view", "assignment", "code", "news", "y", "e"]); w.writeheader(); w.writerows(out)

# Descriptive tables: reference sample left out from here on.
vis = [r for r in rows if r["name"] not in hidden]

cur = {}
for r in csv.DictReader(open(f"{ROOT}/data/derived/curlie-columns.csv")):
    cats = [c for c in r["cl_cats"].split(";") if c]
    eng = [c for c in cats if not c.startswith("World/")]
    cur[r["domain"]] = eng[0].split("/")[0] if eng else ("World only" if cats else "no Curlie")
kind = lambda r: cur.get(r["name"], "no Curlie")

led = {}
for req, date, lst in list(csv.reader(open(LEDGER)))[3:]:
    for t in re.split(r"[\s,;]+", lst):
        t = re.sub(r"^www\.", "", re.sub(r"^https?://", "", t.strip().lower()).split("/")[0])
        if t: led.setdefault(t, req)

def table(title, groups, pool_below=None, pool_label=None):
    print(f"\n{title}")
    print(f"  {'group':<28} {'names':>7} {'refused':>8} {'expected':>9} {'O/E':>6} {'excess':>7}")
    g = collections.defaultdict(list)
    for k, r in groups: g[k].append(r)
    if pool_below is not None:
        small = [k for k, v in g.items() if sum(x["refused"] for x in v) < pool_below]
        for k in small: g[pool_label] += g.pop(k)
    tot_ex = sum(sum(x["refused"] for x in v) - sum(x["exp"] for x in v) for v in g.values())
    res = []
    for k, v in g.items():
        o = sum(x["refused"] for x in v); e = sum(x["exp"] for x in v)
        res.append((k, len(v), o, e))
    for k, n, o, e in sorted(res, key=lambda t: -(t[2] - t[3])):
        print(f"  {k:<28} {n:>7} {o:>8} {e:>9.1f} {o / e if e else float('nan'):>6.2f} {o - e:>7.1f}")
    return res, tot_ex

for a in "ABC":
    e_non = [r for r in vis if r[a] in eu[a] and not r["news"]]
    o = sum(r["refused"] for r in e_non); ex = sum(r["exp"] for r in e_non)
    print(f"\n===== Assignment {a}: EU non-news names {len(e_non)}, refused {o}, expected {ex:.1f}, O/E {o / ex:.2f}")
    res, tot = table(f"[{a}] EU non-news by member state (states with < 3 refusals pooled)",
                     [(r[a], r) for r in e_non], 3, "other EU")
    named = sorted([t for t in res if t[0] != "other EU"], key=lambda t: -(t[2] - t[3]))
    top3 = sum(t[2] - t[3] for t in named[:3])
    print(f"  top 3 states carry {top3:.1f} of {tot:.1f} excess ({100 * top3 / tot:.0f}%)" if tot > 0 else "  no excess")
    table(f"[{a}] EU non-news by Curlie kind (pooling of kinds with < 3 refusals not in the plan)", [(kind(r), r) for r in e_non], 3, "other kinds")
    table(f"[{a}] EU non-news, press family vs retained (refused and O/E columns not in the plan)",
          [("press family" if r["press"] else "retained", r) for r in e_non])
    for lab, sel in [("press family", True), ("retained", False)]:
        s = [r for r in e_non if r["press"] == sel]
        bands = collections.Counter(r["band"] for r in s); kinds = collections.Counter(kind(r) for r in s)
        print(f"  {lab}: rank bands {dict(sorted(bands.items()))}; top kinds {kinds.most_common(5)}")
    rl = [r for r in e_non if r["refused"]]
    lr = collections.Counter(led.get(r["name"], "(not in ledger)") for r in rl)
    print(f"  EU non-news refusals by ledger requester: {lr.most_common(8)}")
