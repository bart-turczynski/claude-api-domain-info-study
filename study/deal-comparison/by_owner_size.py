#!/usr/bin/env python3
"""Post hoc: the primary deal comparison split by owner size.

usage: python3 by_owner_size.py <repo with data/> > by_owner_size.out

Not in the frozen plan. An outside review of the paper (2026-12-07) pointed out that the plan's cells
do not hold owner size, while the overlap table shows that deal sites sit mostly with large owners and
that large owners are refused more often, deal or not. Only stored data are read; the frozen run is
not changed.

Sites, families, exclusions and the full 100k are those of full-100k/ (deal_comparison.arms). Owners
with a recorded lawsuit are left out on both sides, as no litigant site is supported in the primary.
Owner size counts the family's names in the top 100k, news-like or not, as in the overlap table.
Expected gives each deal site the refusal rate of the comparison sites in its cell. Intervals are
percentiles over resamples of whole owners on both sides; a resample in which a needed cell is empty is
dropped and counted.

The last three tables hold owners with one name and owners with two to nine apart, and add the ratio per owner:
the average refused share of the owners over their average expected share, as in the frozen comparison
(added after a second outside review). Their `dropped` counts the resamples per site.
"""
import collections
import os
import random
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
import deal_comparison as dc  # noqa: E402

SMALL, LARGE = "1-9", "10+"
CELLS = (("owner size, opt-out", ("size", "opt")),
         ("owner size, opt-out, rank band", ("size", "opt", "band3")),
         ("owner size, opt-out, rank band, region", ("size", "opt", "band3", "region")))


FINE = (("opt-out", ("fine", "opt")),
        ("opt-out, rank band", ("fine", "opt", "band3")),
        ("opt-out, rank band, region", ("fine", "opt", "band3", "region")))


def fine(n):
    return "1" if n == 1 else "2-9" if n < 10 else LARGE


def group(n):
    return LARGE if n >= 10 else SMALL


def cell(x, keys):
    return tuple(x[k] for k in keys)


def by_owner(rows):
    out = collections.defaultdict(list)
    for x in rows:
        out[x["owner"]].append(x)
    return out


def rates(owners, keys):
    n, k = collections.Counter(), collections.Counter()
    for rows in owners:
        for x in rows:
            c = cell(x, keys)
            n[c] += 1
            k[c] += x["refused"]
    return {c: k[c] / n[c] for c in n}


def ratio(owners, rate, keys):
    """(observed, expected) over the sites of these owners, or None when a cell has no rate."""
    o = e = 0.0
    for rows in owners:
        for x in rows:
            c = cell(x, keys)
            if c not in rate:
                return None
            o += x["refused"]
            e += rate[c]
    return o, e


def estimate(deal, comp, keys, resamples=dc.RESAMPLES, seed=dc.SEED):
    """One row: the deal sites whose cell holds a comparison site, against that cell's rate."""
    comp_owners = [v for _, v in sorted(by_owner(comp).items())]
    rate = rates(comp_owners, keys)
    used = [x for x in deal if cell(x, keys) in rate]
    owners = [v for _, v in sorted(by_owner(used).items())]
    o, e = ratio(owners, rate, keys)
    rnd = random.Random(seed)
    sims, dropped = [], 0
    for _ in range(resamples):
        r = rates(rnd.choices(comp_owners, k=len(comp_owners)), keys)
        got = ratio(rnd.choices(owners, k=len(owners)), r, keys)
        if got is None or got[1] == 0:
            dropped += 1
        else:
            sims.append(got[0] / got[1])
    families = collections.defaultdict(set)
    for x in comp:
        families[cell(x, keys)].add(x["owner"])
    supported = sum(1 for x in used if len(families[cell(x, keys)]) >= dc.MIN_FAMILIES)
    low, high = dc.interval(sims)
    return {"sites": len(used), "all": len(deal), "owners": len(owners), "refused": int(o), "expected": e,
            "oe": o / e, "low": low, "high": high, "dropped": dropped, "supported": supported}


def owner_ratio(owners, rate, keys):
    """Average refused share of the owners over their average expected share, or None without a rate."""
    o = e = 0.0
    for rows in owners:
        if any(cell(x, keys) not in rate for x in rows):
            return None
        o += sum(x["refused"] for x in rows) / len(rows)
        e += sum(rate[cell(x, keys)] for x in rows) / len(rows)
    return o / e if e else None


def per_owner(deal, comp, keys, resamples=dc.RESAMPLES, seed=dc.SEED):
    comp_owners = [v for _, v in sorted(by_owner(comp).items())]
    rate = rates(comp_owners, keys)
    owners = [v for _, v in sorted(by_owner([x for x in deal if cell(x, keys) in rate]).items())]
    rnd = random.Random(seed)
    sims = []
    for _ in range(resamples):
        r = rates(rnd.choices(comp_owners, k=len(comp_owners)), keys)
        got = owner_ratio(rnd.choices(owners, k=len(owners)), r, keys)
        if got is not None:
            sims.append(got)
    return (owner_ratio(owners, rate, keys), *dc.interval(sims))


def main(repo):
    data = os.path.join(repo, "data")
    dc.verify(data)
    ctx, extra = dc.load(data, full=True)
    deal, comp, _ = dc.arms(ctx, extra["news"])
    size = collections.Counter(dc.fam_of(ctx.fam, r) for r in ctx.names)
    for x in comp:
        x["owner"] = x.pop("family")
    deal, comp = ([x for x in rows if not x["lit"]] for rows in (deal, comp))
    for x in deal + comp:
        x["size"] = group(size[x["owner"]])
        x["fine"] = fine(size[x["owner"]])

    print("Post hoc: deal sites of owners with no recorded lawsuit, by owner size (names in the top 100k)\n")
    print("===== Sites: owner size, side, opt-out")
    print(f"  {'group':<30}{'sites':>7}{'refused':>9}{'owners':>8}")
    for s in (SMALL, LARGE):
        for side, rows in (("deal", deal), ("comparison", comp)):
            for label, keep in (("no", (False,)), ("yes", (True,)), ("any", (False, True))):
                g = [x for x in rows if x["size"] == s and x["opt"] in keep]
                print(f"  {f'{s}, {side}, {label}':<30}{len(g):>7,}{sum(x['refused'] for x in g):>9,}"
                      f"{len({x['owner'] for x in g}):>8,}")
    for i, (name, keys) in enumerate(CELLS, 1):
        print(f"\n===== Cells {i}: expected from comparison sites of the same {name}")
        print(f"  {'size':<12}{'sites':>7}{'of':>6}{'owners':>8}{'refused':>9}{'expected':>10}{'O/E':>7}"
              f"{'low':>7}{'high':>7}{'dropped':>9}{'supported':>11}")
        for s in (SMALL, LARGE):
            r = estimate([x for x in deal if x["size"] == s], [x for x in comp if x["size"] == s], keys)
            print(f"  {s:<12}{r['sites']:>7}{r['all']:>6}{r['owners']:>8}{r['refused']:>9}{r['expected']:>10.1f}"
                  f"{r['oe']:>7.2f}{r['low']:>7.2f}{r['high']:>7.2f}{r['dropped']:>9}{r['supported']:>11}")
    for i, (name, keys) in enumerate(FINE, 1):
        print(f"\n===== Apart {i}: owners with one name and with two to nine held apart; same {name}")
        print(f"  {'size':<12}{'sites':>7}{'refused':>9}{'expected':>10}{'O/E':>7}{'low':>7}{'high':>7}{'dropped':>9}"
              f"{'owner':>7}{'olow':>7}{'ohigh':>7}")
        for label, keep in (("1", ("1",)), ("2-9", ("2-9",)), ("1-9", ("1", "2-9"))):
            d, c = ([x for x in rows if x["fine"] in keep] for rows in (deal, comp))
            r, p = estimate(d, c, keys), per_owner(d, c, keys)
            print(f"  {label:<12}{r['sites']:>7}{r['refused']:>9}{r['expected']:>10.1f}{r['oe']:>7.2f}{r['low']:>7.2f}"
                  f"{r['high']:>7.2f}{r['dropped']:>9}{p[0]:>7.2f}{p[1]:>7.2f}{p[2]:>7.2f}")
    print(f"\nsupported: deal sites whose cell holds comparison sites of at least {dc.MIN_FAMILIES} owners, "
          "the plan's floor.")
    print(f"dropped: resamples, of {dc.RESAMPLES:,}, in which a needed cell was empty.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
