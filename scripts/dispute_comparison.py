"""Dispute comparison, as frozen in study/dispute-comparison/plan.md (with amendment 1).

Offline: joins the frozen lawsuit frame (study/dispute-comparison/{parties,sites,cases}.csv) to the stored
Tranco 100k answers (run domaininfo-tranco-PY2NJ). No domain_info call.

    python3 -I scripts/dispute_comparison.py run --data-dir <repo>/data [--out study/dispute-comparison]

Reference-sample names (study/reference/sample.csv) are dropped before anything is counted, as the plan
says. `--reference ""` keeps them: the full-100k run of the final numbers pass, a
departure from the plan, written to study/dispute-comparison/full-100k/.
"""
import argparse
import csv
import json
import os
import random
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))
import reference_sample as rs  # noqa: E402  (news-like signal and rank bands, copied from the probe)

FRAME = os.path.join(HERE, "study", "dispute-comparison")
DEALS = os.path.join(HERE, "study", "country-explain", "research", "deals.csv")
REFERENCE = os.path.join(HERE, "study", "reference", "sample.csv")
RUN_ID = "domaininfo-tranco-PY2NJ"
DEAL_CUTOFF = "2026-10"  # amendment 1: announced year-month on or before this
MIN_FAMILIES = 20
RESAMPLES = 2000
SEED = 20261204
COUNTRY = {"United States": "US", "United States of America": "US", "Canada": "CA", "United Kingdom": "GB"}
TLD = {"ca": "CA", "uk": "GB", "us": "US"}
INCIDENT_OWNERS = ("nikkei", "wbd")  # owners in the 100k whose pages the frame builder's fetch tool refused


def read_csv(path):
    old = csv.field_size_limit(1 << 26)  # Curlie cells exceed the default; restored after the read
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    finally:
        csv.field_size_limit(old)


def first(value):
    return next((v for v in (value or "").split(";") if v.strip()), "")


# ---------------------------------------------------------------- inputs

def load_names(data_dir):
    out = {}
    for r in read_csv(os.path.join(data_dir, "derived", "domaininfo-names.csv")):
        if r["run_id"] != RUN_ID:
            sys.exit(f"unexpected run_id {r['run_id']}")
        if r["can_fetch"] not in ("true", "false"):
            continue  # a failure: never counted as allowed (the run has none)
        out[r["name"]] = {"rank": int(r["rank"]), "refused": r["can_fetch"] == "false"}
    return out


def news_like(data_dir):
    wd = set()
    for r in read_csv(os.path.join(data_dir, "derived", "wikidata-facts.csv")):
        labels = {s for part in (r["wd_p31_label"] or "").split(";") for s in part.split("|") if s}
        if any(rs.NEWS.search(l) and not rs.NOT_NEWS.search(l) for l in labels):
            wd.add(r["domain"])
    cl = set()
    for r in read_csv(os.path.join(data_dir, "derived", "curlie-columns.csv")):
        if r["cl_match_kind"] == "root" and any(rs.CNEWS & set(p.split("/")) for p in (r["cl_cats"] or "").split(";")):
            cl.add(r["domain"])
    return wd | cl


def haiku_news(data_dir):
    return {r["domain"] for r in read_csv(os.path.join(data_dir, "derived", "haiku-columns.csv"))
            if r["news_publisher_haiku"] == "yes"}


def countries(data_dir):
    return {r["domain"]: first(r["wd_p159_country_label"])
            for r in read_csv(os.path.join(data_dir, "derived", "wikidata-facts.csv"))}


def families(data_dir):
    return {r["domain"]: (r["family_wd"] or "", r["family_label"] or "")
            for r in read_csv(os.path.join(data_dir, "derived", "owner-families.csv"))}


def country_group(root, hq, tld_only=False):
    if not tld_only and hq.get(root):
        return COUNTRY.get(hq[root], "other")
    return TLD.get(root.rsplit(".", 1)[-1], "other")


def deal_roots(deal_rows, kinds):
    roots, late = set(), 0
    for r in deal_rows:
        if r["kind"] not in kinds:
            continue
        if r["announced"][:7] > DEAL_CUTOFF:
            late += 1
            continue
        roots.update(d.strip().lower() for d in r["main_domains"].split(";") if d.strip())
    return roots, late


def expand_by_family(roots, fam):
    keys = {k for r in roots for k in fam.get(r, ("", "")) if k}
    return set(roots) | {r for r, ks in fam.items() if any(k and k in keys for k in ks)}


def exclusions(frame_dir=FRAME):
    """Roots of V parties the frame has no site rows for (review correction, README "Corrections"):
    kept out of the comparison group, never added to the exposure."""
    path = os.path.join(frame_dir, "comparison-exclusions.csv")
    return {r["root"] for r in read_csv(path)} if os.path.exists(path) else set()


def sector_of_clusters(frame_dir=FRAME):
    """Most common sector among a cluster's content-publisher parties (ties: alphabetical)."""
    counts = defaultdict(lambda: defaultdict(int))
    parties = {p["party_id"]: p for p in read_csv(os.path.join(frame_dir, "parties.csv"))}
    for s in read_csv(os.path.join(frame_dir, "sites.csv")):
        p = parties[s["party_id"]]
        if p["content_publisher"] == "yes":
            counts[s["owner_cluster"]][p["sector"]] += 1
    return {c: sorted(v.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] for c, v in counts.items()}


def frame(frame_dir=FRAME):
    """Owner clusters with their classes, and frame roots in the 100k per cluster."""
    cases = {c["case_id"]: c["class"] for c in read_csv(os.path.join(frame_dir, "cases.csv"))}
    parties = {p["party_id"]: p for p in read_csv(os.path.join(frame_dir, "parties.csv"))}
    classes = defaultdict(set)
    roots = defaultdict(set)
    named = defaultdict(set)
    for s in read_csv(os.path.join(frame_dir, "sites.csv")):
        p = parties.get(s["party_id"])
        if p is None:
            sys.exit(f"sites.csv: unknown party {s['party_id']}")
        c = s["owner_cluster"]
        if p["content_publisher"] == "yes":
            classes[c].update(cases[i] for i in p["case_ids"].split(";") if i in cases)
        if s["in_tranco_100k"] == "yes" and s["registrable_root"]:
            roots[c].add(s["registrable_root"])
            if s["site_kind"] == "named_party_site":
                named[c].add(s["registrable_root"])
    return dict(classes), dict(roots), dict(named)


def cluster_kind(cls):
    if "A" in cls and "V" in cls:
        return "AV"
    if "A" in cls:
        return "A"
    if "V" in cls:
        return "V"
    if "V-late" in cls:
        return "V-late"
    return None  # V-tm / V-reg / non-content only: not an exposure, not excluded from comparison


# ---------------------------------------------------------------- design

def design(names, universe, hq, fam, deals, classes, roots, named, *, tld_only=False, named_only=False,
           drop_clusters=(), drop_deal=False, extra_excluded=frozenset()):
    kinds = {c: cluster_kind(cls) for c, cls in classes.items()}
    frame_roots = set(extra_excluded)
    for c, rr in roots.items():
        if kinds.get(c):
            frame_roots |= rr
    excluded_keys = {k for r in frame_roots for k in fam.get(r, ("", "")) if k}

    def deal_of(rs_):
        return any(r in deals for r in rs_)

    exposed = {}  # root -> owner
    for c, rr in roots.items():
        if kinds.get(c) != "V" or c in drop_clusters:
            continue
        use = named.get(c, set()) if named_only else rr
        for r in use:
            if r in universe:
                exposed.setdefault(r, c)
    cluster_deal = {c: deal_of(roots.get(c, set())) for c in roots}

    comparison = {}
    for r in universe:
        if r in frame_roots or any(k and k in excluded_keys for k in fam.get(r, ("", ""))):
            continue
        fw, fl = fam.get(r, ("", ""))
        comparison[r] = fw or fl or "R:" + r

    def stratum(r, deal):
        return (deal, rs.band(names[r]["rank"]), country_group(r, hq, tld_only))

    exp_rows = [{"root": r, "owner": c, "stratum": stratum(r, cluster_deal[c]), "refused": names[r]["refused"]}
                for r, c in sorted(exposed.items())]
    cmp_rows = [{"root": r, "family": f, "stratum": stratum(r, r in deals), "refused": names[r]["refused"]}
                for r, f in sorted(comparison.items())]
    if drop_deal:
        exp_rows = [x for x in exp_rows if not x["stratum"][0]]
        cmp_rows = [x for x in cmp_rows if not x["stratum"][0]]
    return exp_rows, cmp_rows, kinds


def collapse(st, level):
    deal, band, country = st
    return (deal, band, "*") if level == 1 else (deal, "*", "*") if level == 2 else st


def rates(cmp_rows, level=0):
    n, k, fams = defaultdict(int), defaultdict(int), defaultdict(set)
    for x in cmp_rows:
        s = collapse(x["stratum"], level)
        n[s] += 1
        k[s] += x["refused"]
        fams[s].add(x["family"])
    return {s: k[s] / n[s] for s in n}, {s: len(f) for s, f in fams.items()}


def assign(exp_rows, cmp_rows, ladder=False):
    """Each exposed row gets (stratum used, expected rate) or None when unsupported."""
    levels = (0, 1, 2) if ladder else (0,)
    tables = {lv: rates(cmp_rows, lv) for lv in levels}
    out = []
    for x in exp_rows:
        got = None
        for lv in levels:
            rate, nf = tables[lv]
            s = collapse(x["stratum"], lv)
            if nf.get(s, 0) >= MIN_FAMILIES:
                got = (s, rate[s])
                break
        out.append(got)
    return out


def estimates(exp_rows, assigned):
    rows = [(x, a) for x, a in zip(exp_rows, assigned) if a]
    o = sum(x["refused"] for x, _ in rows)
    e = sum(a[1] for _, a in rows)
    per = defaultdict(list)
    for x, a in rows:
        per[x["owner"]].append((x["refused"], a[1]))
    ratios = owner_ratios(per)
    return {
        "roots": len(rows), "owners": len(per), "observed": o, "expected": round(e, 3),
        "oe_domain": (o / e) if e > 0 else None,
        "oe_owner": (sum(ratios) / len(ratios)) if ratios else None,
        "owners_zero_expected": len(per) - len(ratios),
    }


def owner_ratios(per):
    """Plan: each owner's mean observed over its mean expected, averaged with equal weight per owner.
    An owner whose expected is 0 has no ratio and is left out (counted in owners_zero_expected)."""
    out = []
    for vals in per.values():
        me = sum(v[1] for v in vals) / len(vals)
        if me > 0:
            out.append((sum(v[0] for v in vals) / len(vals)) / me)
    return out


def bootstrap(exp_rows, cmp_rows, assigned, seed=SEED, resamples=RESAMPLES):
    """Owner families resampled in both groups; comparison stratum rates recomputed each time.
    Support (which strata are used) stays as in the point estimate."""
    rnd = random.Random(seed)
    by_owner = defaultdict(list)
    for x, a in zip(exp_rows, assigned):
        if a:
            by_owner[x["owner"]].append((x, a[0]))
    by_fam = defaultdict(list)
    for x in cmp_rows:
        by_fam[x["family"]].append(x)
    owners, fams = sorted(by_owner), sorted(by_fam)
    level = {a[0]: (0 if a[0][2] != "*" else 1 if a[0][1] != "*" else 2) for a in assigned if a}
    bases = {}
    for lv in set(level.values()) or {0}:
        bases.update(rates(cmp_rows, lv)[0])
    out_d, out_o = [], []
    for _ in range(resamples):
        n, k = defaultdict(int), defaultdict(int)
        for f in (rnd.choice(fams) for _ in fams):
            for x in by_fam[f]:
                for lv in set(level.values()) or {0}:
                    s = collapse(x["stratum"], lv)
                    n[s] += 1
                    k[s] += x["refused"]
        rate = {s: k[s] / n[s] for s in n}
        o = e = 0.0
        per = {}
        for i, ow in enumerate(rnd.choice(owners) for _ in owners):
            vals = []
            for x, s in by_owner[ow]:
                r_ = rate.get(s, bases[s])
                o += x["refused"]
                e += r_
                vals.append((x["refused"], r_))
            per[i] = vals
        if e > 0:
            out_d.append(o / e)
        ratios = owner_ratios(per)
        if ratios:
            out_o.append(sum(ratios) / len(ratios))
    return interval(out_d), interval(out_o)


def interval(xs):
    if not xs:
        return None
    xs = sorted(xs)
    return [round(xs[int(0.025 * (len(xs) - 1))], 3), round(xs[int(0.975 * (len(xs) - 1))], 3)]


def reading(res):
    d, o = res.get("ci_domain"), res.get("ci_owner")
    if not d or not o or res["owners"] < 10:
        return "descriptive"
    above = d[0] > 1 and o[0] > 1
    below = d[1] < 1 and o[1] < 1
    return "associated (above 1)" if above else "associated (below 1)" if below else "descriptive"


def analyse(exp_rows, cmp_rows, ladder=False, boot=True):
    assigned = assign(exp_rows, cmp_rows, ladder)
    res = estimates(exp_rows, assigned)
    res["exposed_roots_all"] = len(exp_rows)
    res["exposed_owners_all"] = len({x["owner"] for x in exp_rows})
    res["excluded_roots"] = res["exposed_roots_all"] - res["roots"]
    res["excluded_owners"] = res["exposed_owners_all"] - res["owners"]
    res["comparison_roots"] = len(cmp_rows)
    res["comparison_families"] = len({x["family"] for x in cmp_rows})
    if boot and res["roots"]:
        res["ci_domain"], res["ci_owner"] = bootstrap(exp_rows, cmp_rows, assigned)
    res["reading"] = reading(res)
    counts = defaultdict(int)
    for x, a in zip(exp_rows, assigned):
        if a:
            counts[x["owner"]] += 1
    top3 = sum(sorted(counts.values(), reverse=True)[:3])
    res["top3_owner_share"] = round(top3 / res["roots"], 3) if res["roots"] else None
    for key in ("oe_domain", "oe_owner"):
        if res[key] is not None:
            res[key] = round(res[key], 3)
    return res, assigned


def balance(exp_rows, cmp_rows):
    out = {}
    for i, name in enumerate(("deal", "band", "country")):
        rows = defaultdict(lambda: {"exposed_roots": 0, "exposed_owners": set(), "comparison_roots": 0,
                                    "comparison_families": set()})
        for x in exp_rows:
            v = rows[str(x["stratum"][i])]
            v["exposed_roots"] += 1
            v["exposed_owners"].add(x["owner"])
        for x in cmp_rows:
            v = rows[str(x["stratum"][i])]
            v["comparison_roots"] += 1
            v["comparison_families"].add(x["family"])
        out[name] = {k: {"exposed_roots": v["exposed_roots"], "exposed_owners": len(v["exposed_owners"]),
                         "comparison_roots": v["comparison_roots"],
                         "comparison_families": len(v["comparison_families"])} for k, v in sorted(rows.items())}
    return out


# ---------------------------------------------------------------- run

def full_out(reference, out):
    """A run that keeps the reference sample (--reference "") departs from the plan: never into the frozen
    folder, nor over a run that is not a full-100k one."""
    if reference:
        return False
    real = os.path.realpath(out)
    if real == os.path.realpath(FRAME):
        sys.exit('a --reference "" run may not write into the plan\'s folder; pass --out')
    prior = os.path.join(real, "results.json")
    if os.path.exists(prior):
        with open(prior, encoding="utf-8") as f:
            if not json.load(f).get("notes", {}).get("full_100k_departure_from_plan"):
                sys.exit(f"{out} holds a run that is not a full-100k one; choose another folder")
    return True


def run(a):
    full = full_out(a.reference, a.out)
    names = load_names(a.data_dir)
    ref = {r["name"] for r in read_csv(a.reference)} if a.reference else set()
    ref_in = {n for n in names if n in ref}
    for n in ref_in:
        del names[n]
    hq, fam = countries(a.data_dir), families(a.data_dir)
    deal_rows = read_csv(DEALS)
    deals_all, late_all = deal_roots(deal_rows, {"license", "partnership"})
    deals_lic, _ = deal_roots(deal_rows, {"license"})
    deals_all, deals_lic = expand_by_family(deals_all, fam), expand_by_family(deals_lic, fam)
    classes, roots, named = frame()
    probe = news_like(a.data_dir) & set(names)
    haiku = haiku_news(a.data_dir) & set(names)

    def frame_ref_count():
        return len({r for rr in roots.values() for r in rr} & ref)

    excl = exclusions()
    base = dict(names=names, hq=hq, fam=fam, classes=classes, roots=roots, named=named, extra_excluded=excl)
    variants = {
        "primary": dict(universe=probe, deals=deals_all),
        "no_deal_holders": dict(universe=probe, deals=deals_all, drop_deal=True),
        "license_only": dict(universe=probe, deals=deals_lic),
        "named_party_sites_only": dict(universe=probe, deals=deals_all, named_only=True),
        "collapse_ladder": dict(universe=probe, deals=deals_all),
        "haiku_universe": dict(universe=haiku, deals=deals_all),
        "country_tld_only": dict(universe=probe, deals=deals_all, tld_only=True),
        "without_incident_owners": dict(universe=probe, deals=deals_all, drop_clusters=INCIDENT_OWNERS),
    }
    results, primary_rows = {}, None
    for key, kw in variants.items():
        exp_rows, cmp_rows, kinds = design(**base, **kw)
        res, assigned = analyse(exp_rows, cmp_rows, ladder=(key == "collapse_ladder"))
        results[key] = res
        if key == "primary":
            primary_rows = (exp_rows, cmp_rows, assigned, kinds)
            results["balance"] = balance(exp_rows, cmp_rows)
    exp_rows, cmp_rows, assigned, kinds = primary_rows

    # A, AV and V-late owners: matched cases and descriptive counts (no estimate).
    rate0, nf0 = rates(cmp_rows, 0)
    cases = []
    for c, rr in sorted(roots.items()):
        if kinds.get(c) not in ("A", "AV", "V-late"):
            continue
        for r in sorted(rr & probe):
            deal = any(x in deals_all for x in rr)
            st = (deal, rs.band(names[r]["rank"]), country_group(r, hq))
            cases.append({"class": kinds[c], "owner": c, "root": r, "rank": names[r]["rank"],
                          "stratum": "/".join(map(str, st)), "refused": names[r]["refused"],
                          "comparison_rate": round(rate0.get(st, float("nan")), 4) if st in rate0 else None,
                          "comparison_families": nf0.get(st, 0)})
    out_of_universe = defaultdict(lambda: [0, 0])
    for c, rr in roots.items():
        if kinds.get(c) == "V":
            for r in rr - probe:
                if r in names:
                    out_of_universe[c][0] += 1
                    out_of_universe[c][1] += names[r]["refused"]
    results["v_roots_outside_universe"] = {"roots": sum(v[0] for v in out_of_universe.values()),
                                           "refused": sum(v[1] for v in out_of_universe.values()),
                                           "owners": len(out_of_universe)}
    sector = sector_of_clusters()
    by_sector = defaultdict(lambda: {"owners": set(), "roots": 0, "supported_roots": 0})
    for x, s_ in zip(exp_rows, assigned):
        v = by_sector[sector.get(x["owner"], "unknown")]
        v["owners"].add(x["owner"])
        v["roots"] += 1
        v["supported_roots"] += bool(s_)
    results["exposed_by_sector"] = {k: {**v, "owners": len(v["owners"])} for k, v in sorted(by_sector.items())}
    unsup = defaultdict(lambda: {"roots": 0, "owners": set()})
    for x, s_ in zip(exp_rows, assigned):
        if not s_:
            u = unsup["/".join(map(str, x["stratum"]))]
            u["roots"] += 1
            u["owners"].add(x["owner"])
    results["unsupported_strata"] = {k: {"roots": v["roots"], "owners": len(v["owners"])} for k, v in sorted(unsup.items())}
    results["comparison_exclusions_in_universe"] = len(excl & probe)
    results["notes"] = {
        "reference_names_dropped_from_100k": len(ref_in),
        "reference_names_in_frame": frame_ref_count(),
        "deal_rows_after_cutoff": late_all,
        "universe_probe": len(probe), "universe_haiku": len(haiku),
        "owner_kinds": {k: sum(1 for v in kinds.values() if v == k) for k in ("A", "AV", "V", "V-late")},
    }
    if full:
        results["notes"]["full_100k_departure_from_plan"] = True
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1, sort_keys=True)
        f.write("\n")
    cols = ["owner", "root", "rank", "stratum", "refused", "expected"]
    with open(os.path.join(a.out, "exposed-roots.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for x, s in zip(exp_rows, assigned):
            w.writerow([x["owner"], x["root"], names[x["root"]]["rank"], "/".join(map(str, x["stratum"])),
                        str(x["refused"]).lower(), round(s[1], 4) if s else "unsupported"])
    with open(os.path.join(a.out, "a-cases.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cases[0]) if cases else ["class"])
        w.writeheader()
        for c in cases:
            w.writerow({**c, "refused": str(c["refused"]).lower()})
    print(json.dumps({k: results[k] for k in variants}, indent=1, sort_keys=True))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data-dir", default=os.path.join(HERE, "data"))
    r.add_argument("--out", default=FRAME)
    r.add_argument("--reference", default=REFERENCE, help="names to drop (default: the reference sample, as planned); \"\" drops none")
    r.set_defaults(func=run)
    a = p.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main()
