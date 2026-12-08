"""Deal comparison, as frozen in study/deal-comparison/plan.md.

Offline: joins the frozen deal frame (study/deal-frame/) to the stored Tranco 100k answers (run
domaininfo-tranco-PY2NJ), with lawsuits (study/dispute-comparison/) and Common Crawl opt-outs held
apart. No domain_info call. Standard library only.

    python3 -I scripts/deal_comparison.py run --data-dir <repo>/data --out <dir> [--permute-seed N]
    python3 -I scripts/deal_comparison.py manifest --data-dir <repo>/data [--force]

`run` checks every input against study/deal-comparison/manifest.sha256 first and stops on a
mismatch. With --permute-seed, can_fetch is shuffled over the real names (seeded) before anything
else uses it, and every output says PERMUTED. `manifest` writes the manifest from the files on
disk (it hashes them; it reads no column of any of them) and refuses to overwrite one without
--force. Before writing, the outputs are checked for reference-sample names; a hit stops the run.

Reference-sample names (study/reference/sample.csv), with their www. forms, subdomains and
parents, are dropped from both arms after the owner-family exclusions, counted, and never listed.
With --full-100k they are kept (the final numbers pass, after labelling ended): a
departure from the frozen plan, written outside the frozen run's folder and tagged in every output.

Implementation choices (where the plan is silent; the simplest reading, stated here)
------------------------------------------------------------------------------------
1. Dates. A full date counts if on or before 2026-11-11. A year-month counts only if before
   2026-11; a year-only date only if before 2026. An empty date never counts (the deal row, or the
   opt-out notice, is treated as after the cutoff). The same rule serves deal rows, Anthropic deal
   rows and opt-out notices.
2. Portfolio membership at the cutoff. The frame maps portfolios as of 2026-12-05 and sites.csv has
   no join dates. frame-notes.md records no join after 2026-11-11 (its ownership changes, Vox to
   Penske 2026-06-18, the Lee/USA TODAY swap 2026-09-28 and the Skydance close 2026-10-06, all
   precede it and are already applied), and no join or sale between 2026-11-12 and 2026-12-05 was
   checked. So JOINED_AFTER is empty and no root is excluded on this ground; the mechanism
   (owner, root) -> join date is kept and tested.
3. Kinds of exposure. A root is exposed by a qualifying site row (non-Anthropic partner, kind
   license or partnership, announced on or before the cutoff). Non-Anthropic deal roots with no
   qualifying row (only later, undated or data-kind rows) are "other deal roots" (variant 10).
4. Litigant clusters: dispute clusters whose content-publisher parties are in a class V case (V or
   AV, from scripts/dispute_comparison.py). A-only clusters (suits against Anthropic only) are not
   litigant and get no special treatment. The dispute frame's comparison-exclusions.csv roots
   (plaintiffs' flagship sites without a site row) join their owner cluster for families and
   litigant status. Every class V case is checked to be filed on or before the cutoff.
5. Families: union-find over root nodes linked to D:<deal-frame owner> (every sites.csv row),
   C:<dispute owner cluster> (every dispute sites.csv row with a root, plus the exclusions),
   family_wd and family_label (owner-families.csv). The family id shown is the component's first
   key in the order D, C, W, L, R (alphabetical within a kind); a root with none is R:<root>.
6. Region: country-code ending = a two-letter last label (so .io, .co, .tv are country-code
   endings, region "other"); .eu, .uk and .ca map to CA/GB/EU, .us to US. HQ label: first value
   of wd_p159_country_label, split on ";" then "|".
7. Exposed owners for the comparison exclusion: families of every exposed root in the frame,
   inside the universe or not, in the 100k or not.
8. Reference rule: a sample name, its www. form, any subdomain and any parent of it are all
   dropped from both arms (and from every listing), counted per arm.
9. Companion: the same ladder with litigant and opt-out left out (three bands x region; region
   pairs, then all regions, within the band). Strict variant: four bands, no pooling, both for the
   primary strata and for the companion strata.
10. Bootstrap. Comparison families are drawn with random.Random(20261205), exposed owners with
    random.Random(20261206), each in its own stream, so every exposed subset of one design reuses
    the same comparison draws (the tipping point). An empty pool in a resample falls to the next
    pool on the ladder (in the strict variant too, as a fallback only); if the whole chain is
    empty the resample is left out and counted as `resamples_no_pool`.
11. Variants 1-4, 7 and 11 keep the primary comparison group; exposed roots that leave the
    exposed arm (other partners, partnership-only roots in variant 4, group-mapped roots in 7,
    ledger roots in 11) are in neither arm. Variant 7b rebuilds the families from family_wd and
    family_label only (Anthropic, litigant and comparison exclusions all follow those families).
    Variant 11 uses every root of the d5e4a51 ledger (all rows, all kinds and companies, as
    ledger_deals.py tabulated them), kept at study/deal-comparison/ledger-deals-d5e4a51.csv (a
    byte copy of the blob at d5e4a51). Variants 2 and 3 are coded per root (the root's own set of
    qualifying partners); variant 3 is two separate O/E estimates (one partner; two or more), each
    against the primary comparison group.
12. Named-title root: at least one qualifying row whose selection_reason is not
    "group-level deal; title in owner's portfolio..." (portfolio mapping).
13. Tipping point. k* is computed only when the reading is "associated" (after amendment 1), so
    both intervals exclude 1 on the same side; otherwise it is not applicable. Above 1, owners with
    O_i - E_i > 0 are removed in descending order (ties by owner id); below 1, the mirror
    (E_i - O_i > 0). k* is the first k at which either interval includes 1, is missing or has zero
    width. "Multi-root" in the drop-15 check means two or more supported exposed roots (an owner's
    contribution O_i - E_i exists only over its supported roots). Computed for the primary and the
    companion.
14. Overlap table: deal = exposed root (yes/no); owner size counts the family's names in the 100k
    (reference names included: a covariate, not an outcome). Expected uses three-band x region
    refusal rates over all universe roots.
15. Exposed roots outside the universe: sector = site_type_haiku (name-only label).
16. Anthropic cases: every root of an Anthropic-deal family in the 100k (not only news-like),
    with the primary and companion comparison rate of its cell (ladder pool; "unsupported" if
    none). Counts and refused are reported; no expected sum and no O/E (never an estimate).
    Reference-sample roots are withheld and counted.
17. Balance uses the four original rank bands.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))
import dispute_comparison as dc  # noqa: E402  (frame loader, cluster kinds, news-like signal)
import reference_sample as rs  # noqa: E402  (rank bands)

STUDY = os.path.join(HERE, "study", "deal-comparison")
MANIFEST = os.path.join(STUDY, "manifest.sha256")
RUN_ID = "domaininfo-tranco-PY2NJ"
CUTOFF = "2026-11-11"
MIN_FAMILIES = 20
MIN_OWNERS = 10
RESAMPLES = 2000
SEED = 20261205
DROP_TOP = 15
ANTHROPIC = "Anthropic"
EXPOSING_KINDS = ("license", "partnership")
PORTFOLIO_MAPPING = "group-level deal; title in owner's portfolio"
JOINED_AFTER = {}  # (owner, root) -> date the root joined the owner's portfolio; none recorded

# Every input, by key: manifest path ("data/..." lives under --data-dir, the rest under the repo).
INPUTS = {
    "names": "data/derived/domaininfo-names.csv",
    "names_sha": "data/derived/domaininfo.sha256",
    "wikidata": "data/derived/wikidata-facts.csv",
    "curlie": "data/derived/curlie-columns.csv",
    "families": "data/derived/owner-families.csv",
    "haiku": "data/derived/haiku-columns.csv",
    "optout": "data/raw/commoncrawl-optout-20261202/ledger.csv",
    "reference": "study/reference/sample.csv",
    "deals": "study/deal-frame/deals.csv",
    "deal_sites": "study/deal-frame/sites.csv",
    "deal_freeze": "study/deal-frame/frame-freeze.json",
    "cases": "study/dispute-comparison/cases.csv",
    "parties": "study/dispute-comparison/parties.csv",
    "dispute_sites": "study/dispute-comparison/sites.csv",
    "dispute_exclusions": "study/dispute-comparison/comparison-exclusions.csv",
    "dispute_freeze": "study/dispute-comparison/frame-freeze.json",
    "ledger": "study/deal-comparison/ledger-deals-d5e4a51.csv",
}

US = {"United States", "United States of America"}
CA_GB_EU = {"Canada", "United Kingdom", "Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czech Republic",
            "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece", "Hungary", "Ireland", "Italy",
            "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Kingdom of the Netherlands", "Poland",
            "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden"}
CC_CA_GB_EU = {"ca", "uk", "gb", "eu", "at", "be", "bg", "hr", "cy", "cz", "dk", "ee", "fi", "fr", "de", "gr", "hu",
               "ie", "it", "lv", "lt", "lu", "mt", "nl", "pl", "pt", "ro", "sk", "si", "es", "se"}
REGIONS = ("US", "CA/GB/EU", "other", "gTLD-unmapped")
PAIR = {"US": "US+CA/GB/EU", "CA/GB/EU": "US+CA/GB/EU", "other": "other+gTLD", "gTLD-unmapped": "other+gTLD"}
BAND3 = {"1-1k": "1-10k", "1k-10k": "1-10k", "10k-50k": "10k-50k", "50k-100k": "50k-100k"}
LEVELS = (0, 1, 2)
MODES = {  # mode: (band column, keep litigant and opt-out, ladder)
    "primary": ("band3", True, True),
    "companion": ("band3", False, True),
    "strict": ("band4", True, False),
    "strict_companion": ("band4", False, False),
}

read_csv = dc.read_csv


# ---------------------------------------------------------------- manifest

def input_path(key, data_dir):
    rel = INPUTS[key]
    if rel.startswith("data/"):
        return os.path.join(data_dir, rel[len("data/"):])
    return os.path.join(HERE, rel)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_manifest(path=MANIFEST):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                digest, rel = line.rstrip("\n").split("  ", 1)
                out[rel] = digest
    return out


def verify(data_dir, manifest=MANIFEST):
    """Stop unless the manifest lists exactly the inputs and every hash matches; then check the frozen
    frames' own freeze files and the outcome's sha256 file."""
    want = read_manifest(manifest)
    if set(want) != set(INPUTS.values()):
        sys.exit(f"manifest lists {sorted(set(want) ^ set(INPUTS.values()))} differently from the inputs")
    for key, rel in INPUTS.items():
        path = input_path(key, data_dir)
        if not os.path.exists(path):
            sys.exit(f"missing input {rel}")
        got = sha256_file(path)
        if got != want[rel]:
            sys.exit(f"hash mismatch for {rel}: manifest {want[rel][:12]}, file {got[:12]}")
    for key, freeze in (("deal_freeze", ("deals", "deal_sites")),
                        ("dispute_freeze", ("cases", "parties", "dispute_sites"))):
        with open(input_path(key, data_dir), encoding="utf-8") as f:
            frozen = json.load(f)["sha256"]
        for k in freeze:
            if frozen[os.path.basename(INPUTS[k])] != want[INPUTS[k]]:
                sys.exit(f"{INPUTS[k]} differs from its frame freeze")
    with open(input_path("names_sha", data_dir), encoding="utf-8") as f:
        sums = dict(reversed(line.split()) for line in f if line.strip())
    if sums.get("domaininfo-names.csv") != want[INPUTS["names"]]:
        sys.exit("domaininfo-names.csv differs from data/derived/domaininfo.sha256")


def write_manifest(data_dir, manifest=MANIFEST, force=False):
    if os.path.exists(manifest) and not force:
        sys.exit(f"{manifest} exists; pass --force to overwrite it")
    lines = [f"{sha256_file(input_path(k, data_dir))}  {rel}\n" for k, rel in sorted(INPUTS.items(), key=lambda kv: kv[1])]
    with open(manifest, "w", encoding="utf-8") as f:
        f.writelines(lines)


# ---------------------------------------------------------------- small rules

def on_or_before(date, cutoff=CUTOFF):
    """Plan, Exposure: a year-month equal to the cutoff's month, or a year-only date of the cutoff's
    year, counts as after the cutoff; an empty date never counts."""
    date = (date or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        return date <= cutoff
    if re.fullmatch(r"\d{4}-\d{2}", date):
        return date < cutoff[:7]
    if re.fullmatch(r"\d{4}", date):
        return date < cutoff[:4]
    return False


def norm_host(t):
    """As ledger_deals.py: scheme, path and a leading www. removed, lower case."""
    return re.sub(r"^www\.", "", re.sub(r"^https?://", "", t.strip().lower()).split("/")[0])


def optout_roots(rows, cutoff=CUTOFF):
    """rows: the ledger's data rows (publisher, date, list). Returns (hosts dated on or before the
    cutoff, hosts only in later or undated notices)."""
    used, later = set(), set()
    for row in rows:
        if len(row) < 3:
            continue
        hosts = {norm_host(t) for t in re.split(r"[\s,;]+", row[2]) if t.strip()}
        (used if on_or_before(row[1], cutoff) else later).update(h for h in hosts if h)
    return used, later - used


def hq_first(value):
    return dc.first(value).split("|")[0].strip()


def region(root, hq):
    country = hq.get(root, "")
    if country:
        return "US" if country in US else "CA/GB/EU" if country in CA_GB_EU else "other"
    tld = root.rsplit(".", 1)[-1]
    if tld == "us":
        return "US"
    if tld in CC_CA_GB_EU:
        return "CA/GB/EU"
    return "other" if len(tld) == 2 else "gTLD-unmapped"


def band4(rank):
    return rs.band(rank)


class Reference:
    """The blind sample: a name, its www. form, its subdomains and its parents all count."""

    def __init__(self, names):
        self.names = {n.lower() for n in names}
        self.parents = set()
        for n in self.names:
            parts = n.split(".")
            self.parents.update(".".join(parts[i:]) for i in range(1, len(parts) - 1))

    def __contains__(self, root):
        root = root.lower()
        if root in self.names or root in self.parents:
            return True
        parts = root.split(".")
        return any(".".join(parts[i:]) in self.names for i in range(1, len(parts) - 1))


# ---------------------------------------------------------------- families

class UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


KEY_ORDER = {"D": 0, "C": 1, "W": 2, "L": 3, "R": 4}


def build_families(links, sources=("D", "C", "W", "L")):
    """links: iterable of (root, key) with key 'D:..', 'C:..', 'W:..' or 'L:..'. Transitive closure;
    returns root -> family id (the component's first key in D, C, W, L, R order)."""
    uf = UnionFind()
    roots = set()
    for root, key in links:
        if not root or not key or key.split(":", 1)[0] not in sources:
            continue
        roots.add(root)
        uf.union("R:" + root, key)
    comps = collections.defaultdict(list)
    for node in list(uf.parent):
        comps[uf.find(node)].append(node)
    label = {c: min(nodes, key=lambda k: (KEY_ORDER[k.split(":", 1)[0]], k)) for c, nodes in comps.items()}
    return {r: label[uf.find("R:" + r)] for r in roots}


def fam_of(fam, root):
    return fam.get(root, "R:" + root)


# ---------------------------------------------------------------- exposure

def exposure(deal_rows, site_rows, cutoff=CUTOFF, kinds=EXPOSING_KINDS, joined=None):
    """Returns (exposed, other, anthropic):
    exposed: root -> {partners, kinds, named, deals} from qualifying rows (non-Anthropic partner, kind in
             kinds, announced on or before the cutoff, root in the owner's portfolio at the cutoff);
    other:   non-Anthropic deal roots with no qualifying row;
    anthropic: roots with any Anthropic deal row announced on or before the cutoff."""
    joined = JOINED_AFTER if joined is None else joined
    deals = {d["deal_id"]: d for d in deal_rows}
    exposed, seen, anthropic = {}, set(), set()
    for s in site_rows:
        d = deals.get(s["deal_id"])
        if d is None:
            sys.exit(f"sites.csv: unknown deal {s['deal_id']}")
        root = s["registrable_root"].strip().lower()
        if not root:
            continue
        if d["ai_company"] == ANTHROPIC:
            if on_or_before(d["announced"], cutoff):
                anthropic.add(root)
            continue
        seen.add(root)
        if d["kind"] not in kinds or not on_or_before(d["announced"], cutoff):
            continue
        join = joined.get((s["owner"], root))
        if join and not on_or_before(join, cutoff):
            continue
        e = exposed.setdefault(root, {"partners": set(), "kinds": set(), "named": False, "deals": set()})
        e["partners"].add(d["ai_company"])
        e["kinds"].add(d["kind"])
        e["deals"].add(d["deal_id"])
        e["named"] = e["named"] or not s["selection_reason"].startswith(PORTFOLIO_MAPPING)
    return exposed, seen - set(exposed), anthropic


def litigant_clusters(classes, cases):
    """Clusters with a V or AV kind; every class V case must be filed on or before the cutoff."""
    for c in cases:
        dates = re.findall(r"\d{4}(?:-\d{2}){0,2}", c["filed"])  # "2026-06 and 2026-10", "before 2025-04-03"
        if c["class"] == "V" and not any(on_or_before(d) for d in dates):
            sys.exit(f"class V case {c['case_id']} is not dated on or before the cutoff")
    return {c for c, cls in classes.items() if dc.cluster_kind(cls) in ("V", "AV")}


# ---------------------------------------------------------------- context and arms

class Context:
    """Everything the arms need, outcome included (names[root]['refused'])."""

    def __init__(self, names, ref, hq, links, exposed, other, anthropic, litigant_roots, optout):
        self.names, self.ref, self.hq, self.links = names, ref, hq, links
        self.exposed, self.other, self.anthropic = exposed, other, anthropic
        self.litigant_roots, self.optout = litigant_roots, optout
        self.fam = build_families(links)
        self._fams = {("D", "C", "W", "L"): self.fam}
        self.hide = ref  # names never listed in a Markdown table; --full-100k counts them but still hides them

    def families(self, sources=("D", "C", "W", "L")):
        if sources not in self._fams:
            self._fams[sources] = build_families(self.links, sources)
        return self._fams[sources]


def make_row(ctx, root, owner, litigant_fams):
    rank = ctx.names[root]["rank"]
    b4 = band4(rank)
    return {"root": root, "owner": owner, "rank": rank, "band4": b4, "band3": BAND3[b4],
            "region": region(root, ctx.hq), "lit": owner in litigant_fams, "opt": root in ctx.optout,
            "refused": ctx.names[root]["refused"]}


def arms(ctx, universe, *, keep=None, drop_fams=frozenset(), drop_roots=frozenset(), cmp_drop_fams=frozenset(),
         sources=("D", "C", "W", "L")):
    """Exposed and comparison rows. Order: Anthropic-deal families out; exposed roots to the exposed arm;
    roots sharing a family with any exposed root out; then reference names dropped (counted); then
    the variant's own drops."""
    fam = ctx.families(sources)
    anthro = {fam_of(fam, r) for r in ctx.anthropic}
    exp_fams = {fam_of(fam, r) for r in ctx.exposed}
    litigant_fams = {fam_of(fam, r) for r in ctx.litigant_roots}
    exp_rows, cmp_rows = [], []
    dropped = {"exposed": 0, "comparison": 0}
    for r in sorted(universe):
        if r not in ctx.names:
            continue
        f = fam_of(fam, r)
        if f in anthro:
            continue
        if r in ctx.exposed:
            arm = "exposed"
        elif f in exp_fams or f in cmp_drop_fams:
            continue
        else:
            arm = "comparison"
        if r in ctx.ref:
            dropped[arm] += 1
            continue
        if f in drop_fams or r in drop_roots:
            continue
        if arm == "exposed" and keep is not None and not keep(r):
            continue
        row = make_row(ctx, r, f, litigant_fams)
        if arm == "exposed":
            exp_rows.append(row)
        else:
            row["family"] = row.pop("owner")
            cmp_rows.append(row)
    return exp_rows, cmp_rows, dropped


# ---------------------------------------------------------------- cells, ladder, bench

def cell_of(row, mode):
    band_col, keep_strata, _ = MODES[mode]
    if keep_strata:
        return (row[band_col], row["region"], row["lit"], row["opt"])
    return (row[band_col], row["region"], "*", "*")


def collapse(cell, level):
    band, reg, lit, opt = cell
    if level == 0:
        return cell
    if level == 1:
        return (band, PAIR[reg], lit, opt)
    return (band, "*", lit, opt)


def chain(cell, level):
    return [collapse(cell, lv) for lv in range(level, len(LEVELS))]


class Bench:
    """Comparison rates per pool (cell, region pair, all regions), observed and resampled."""

    def __init__(self, cmp_rows, mode, resamples=RESAMPLES, seed=SEED):
        self.mode, self.resamples, self.seed = mode, resamples, seed
        per = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
        for x in cmp_rows:
            c = cell_of(x, mode)
            for lv in LEVELS:
                v = per[x["family"]][collapse(c, lv)]
                v[0] += 1
                v[1] += x["refused"]
        self.fam_ids = sorted(per)
        self.contrib = [[(p, v[0], v[1]) for p, v in per[f].items()] for f in self.fam_ids]
        self.n, self.k, self.nf = collections.Counter(), collections.Counter(), collections.Counter()
        for items in self.contrib:
            for p, n, k in items:
                self.n[p] += n
                self.k[p] += k
                self.nf[p] += 1
        self._draws = None

    def rate(self, pool):
        return self.k[pool] / self.n[pool] if self.n[pool] else None

    def assign(self, cell, ladder):
        """(level, pool) of the first pool with at least MIN_FAMILIES distinct comparison families."""
        for lv in (LEVELS if ladder else (0,)):
            p = collapse(cell, lv)
            if self.nf[p] >= MIN_FAMILIES:
                return lv, p
        return None

    def draws(self):
        """Per resample: pool -> rate over the resampled comparison families (pools with no root absent)."""
        if self._draws is None:
            rnd = random.Random(self.seed)
            F = len(self.fam_ids)
            out = []
            for _ in range(self.resamples):
                n, k = collections.Counter(), collections.Counter()
                picked = collections.Counter(rnd.choices(range(F), k=F)) if F else {}
                for i, m in picked.items():
                    for p, nn, kk in self.contrib[i]:
                        n[p] += m * nn
                        k[p] += m * kk
                out.append({p: k[p] / n[p] for p in n if n[p]})
            self._draws = out
        return self._draws


# ---------------------------------------------------------------- estimates

def interval(xs):
    return dc.interval(xs)


def owner_table(exp_rows, assigned, bench):
    """owner -> list of (refused, observed rate, chain) over supported rows."""
    per = collections.defaultdict(list)
    for x, a in zip(exp_rows, assigned):
        if a:
            lv, p = a
            per[x["owner"]].append((x["refused"], bench.rate(p), chain(collapse(cell_of(x, bench.mode), 0), lv)))
    return per


def point(per):
    """Per site O/E, per owner ratio of owner shares, and the mean-of-ratios diagnostic."""
    o = sum(r for rows in per.values() for r, _, _ in rows)
    e = sum(q for rows in per.values() for _, q, _ in rows)
    so = sum(sum(r for r, _, _ in rows) / len(rows) for rows in per.values())
    se = sum(sum(q for _, q, _ in rows) / len(rows) for rows in per.values())
    ratios = [sum(r for r, _, _ in rows) / sum(q for _, q, _ in rows)
              for rows in per.values() if sum(q for _, q, _ in rows) > 0]
    return {
        "observed": o, "expected": round(e, 3),
        "oe_site": round(o / e, 3) if e > 0 else None,
        "oe_owner": round(so / se, 3) if se > 0 else None,
        "owner_ratio_mean_diagnostic": round(sum(ratios) / len(ratios), 3) if ratios else None,
        "owners_zero_expected": len(per) - len(ratios),
    }


def bootstrap(per, bench, resamples=RESAMPLES, seed=SEED + 1):
    """Exposed owners resampled (whole owners, with multiplicity) against the bench's resampled
    comparison rates; a pool empty in a resample falls to the next pool of its chain."""
    draws = bench.draws()[:resamples]
    owners = sorted(per)
    rnd = random.Random(seed)
    site, own = [], []
    zero_site = zero_owner = no_pool = 0
    for rates in draws:
        picked = rnd.choices(owners, k=len(owners))
        memo = {}
        o = e = so = se = 0.0
        bad = False
        for ow in picked:
            if ow not in memo:
                oi = ei = 0.0
                for r, _, ch in per[ow]:
                    q = next((rates[p] for p in ch if p in rates), None)
                    if q is None:
                        bad = True
                        break
                    oi += r
                    ei += q
                memo[ow] = (oi, ei, len(per[ow]))
            if bad:
                break
            oi, ei, ni = memo[ow]
            o, e, so, se = o + oi, e + ei, so + oi / ni, se + ei / ni
        if bad:
            no_pool += 1
            continue
        if e > 0:
            site.append(o / e)
        else:
            zero_site += 1
        if se > 0:
            own.append(so / se)
        else:
            zero_owner += 1
    return {"ci_site": interval(site), "ci_owner": interval(own), "resamples": len(draws),
            "resamples_zero_expected_site": zero_site, "resamples_zero_expected_owner": zero_owner,
            "resamples_no_pool": no_pool}


def reading(res):
    s, o = res.get("ci_site"), res.get("ci_owner")
    if not s or not o or res.get("owners", 0) < MIN_OWNERS:
        return "descriptive"
    # Plan amendment 1: with no refused exposed root the bootstrap interval collapses to
    # [0, 0]; that is a count, not an interval, so the result stays descriptive.
    if res.get("observed") == 0 or s[0] == s[1] or o[0] == o[1]:
        return "descriptive"
    if s[0] > 1 and o[0] > 1:
        return "associated (above 1)"
    if s[1] < 1 and o[1] < 1:
        return "associated (below 1)"
    return "descriptive"


def analyse(exp_rows, bench, ladder, boot=True, resamples=RESAMPLES):
    assigned = [bench.assign(cell_of(x, bench.mode), ladder) for x in exp_rows]
    per = owner_table(exp_rows, assigned, bench)
    res = {"roots": sum(1 for a in assigned if a), "owners": len(per)}
    res.update(point(per))
    res["exposed_roots_all"] = len(exp_rows)
    res["exposed_owners_all"] = len({x["owner"] for x in exp_rows})
    uns = [x for x, a in zip(exp_rows, assigned) if not a]
    res["unsupported"] = {"roots": len(uns), "owners": len({x["owner"] for x in uns}),
                          "refused": sum(x["refused"] for x in uns)}
    res["pool_level_roots"] = {str(lv): sum(1 for a in assigned if a and a[0] == lv) for lv in LEVELS}
    res["comparison_roots"] = sum(bench.n[p] for p in bench.n if p[1] == "*")
    res["comparison_families"] = len(bench.fam_ids)
    counts = sorted((len(v) for v in per.values()), reverse=True)
    res["top3_owner_share"] = round(sum(counts[:3]) / res["roots"], 3) if res["roots"] else None
    if boot and per:
        res.update(bootstrap(per, bench, resamples))
    res["reading"] = reading(res)
    return res, assigned, per


def contributions(per):
    return {ow: sum(r for r, _, _ in rows) - sum(q for _, q, _ in rows) for ow, rows in per.items()}


def crossed(ci, sign):
    """True once an interval that excluded 1 on side `sign` (+1 above, -1 below) no longer does: it
    includes 1, is missing, or has zero width (amendment 1: a count, not an interval)."""
    if not ci or ci[0] == ci[1]:
        return True
    return ci[0] <= 1 if sign > 0 else ci[1] >= 1


def tipping(per, bench, res, resamples=RESAMPLES):
    """k*: the smallest number of exposed owners, removed in order of their contribution, whose removal
    brings either interval across 1. Runs only when the reading is "associated" (both intervals then
    exclude 1 on the same side, each tracked in that direction). Also the estimate without the 15
    multi-root owners (two or more supported exposed roots) with the largest positive contribution."""
    out = {}
    read = reading(res)
    contrib = contributions(per)
    if read.startswith("associated"):
        sign = 1 if "above" in read else -1
        order = sorted((ow for ow, c in contrib.items() if sign * c > 0), key=lambda ow: (-sign * contrib[ow], ow))
        out["direction"] = "above 1" if sign > 0 else "below 1"
        out["k_star"], out["removed"] = None, []
        for k in range(1, len(order) + 1):
            gone = set(order[:k])
            rest = {ow: v for ow, v in per.items() if ow not in gone}
            if not rest:
                break
            b = bootstrap(rest, bench, resamples)
            if crossed(b["ci_site"], sign) or crossed(b["ci_owner"], sign):
                out["k_star"], out["removed"], out["intervals_at_k_star"] = k, order[:k], b
                break
        if out["k_star"] is None:
            out["note"] = f"not reached after removing all {len(order)} owners with a contribution of that sign"
    else:
        out["k_star"] = None
        out["note"] = "not applicable: the reading is descriptive"
    multi = sorted((ow for ow, rows in per.items() if len(rows) >= 2 and contrib[ow] > 0),
                   key=lambda ow: (-contrib[ow], ow))[:DROP_TOP]
    rest = {ow: v for ow, v in per.items() if ow not in set(multi)}
    drop = {"owners_dropped": len(multi), "dropped": multi, "roots": sum(len(v) for v in rest.values()), "owners": len(rest)}
    drop.update(point(rest))
    if rest:
        drop.update(bootstrap(rest, bench, resamples))
    drop["reading"] = reading(drop)
    out["without_top15_multi_root"] = drop
    return out


# ---------------------------------------------------------------- tables

def balance(exp_rows, cmp_rows):
    out = {}
    for name in ("band4", "region", "lit", "opt"):
        rows = collections.defaultdict(lambda: [0, set(), 0, set()])
        for x in exp_rows:
            v = rows[str(x[name])]
            v[0] += 1
            v[1].add(x["owner"])
        for x in cmp_rows:
            v = rows[str(x[name])]
            v[2] += 1
            v[3].add(x["family"])
        out[name] = {k: {"exposed_roots": v[0], "exposed_owners": len(v[1]), "comparison_roots": v[2],
                         "comparison_families": len(v[3])} for k, v in sorted(rows.items())}
    return out


def size_bucket(n):
    return "1" if n <= 1 else "2-9" if n < 10 else "10+"


def overlap(ctx, universe, news_all):
    """Deal x litigant x opt-out x owner size over the universe; Anthropic-deal roots as their own rows.
    Expected from three-band x region rates over all universe roots."""
    fam = ctx.fam
    anthro = {fam_of(fam, r) for r in ctx.anthropic}
    litigant_fams = {fam_of(fam, r) for r in ctx.litigant_roots}
    size = collections.Counter(fam_of(fam, r) for r in ctx.names)
    uni, anth = [], []
    for r in sorted(news_all):
        if r not in ctx.names or r in ctx.ref:
            continue
        f = fam_of(fam, r)
        x = make_row(ctx, r, f, litigant_fams)
        x["size"] = size_bucket(size[f])
        (anth if f in anthro else uni if r in universe else []).append(x)
    n, k = collections.Counter(), collections.Counter()
    for x in uni:
        c = (x["band3"], x["region"])
        n[c] += 1
        k[c] += x["refused"]
    rate = {c: k[c] / n[c] for c in n}
    cells = collections.defaultdict(lambda: [0, 0, 0.0])
    for group, rows in (("universe", uni), ("anthropic", anth)):
        for x in rows:
            deal = "anthropic-deal family" if group == "anthropic" else ("yes" if x["root"] in ctx.exposed else "no")
            key = (deal, x["lit"], x["opt"], x["size"])
            v = cells[key]
            v[0] += 1
            v[1] += x["refused"]
            v[2] += rate.get((x["band3"], x["region"]), 0.0)
    return [{"deal": d, "litigant": lit, "optout": opt, "owner_size": sz, "roots": v[0], "refused": v[1],
             "expected": round(v[2], 3), "oe": round(v[1] / v[2], 3) if v[2] else None, "small": v[0] < 10}
            for (d, lit, opt, sz), v in sorted(cells.items(), key=lambda kv: tuple(map(str, kv[0])))]


# ---------------------------------------------------------------- load

def load_names(path, permute_seed=None):
    rows = read_csv(path)
    for r in rows:
        if r["run_id"] != RUN_ID:
            sys.exit(f"unexpected run_id {r['run_id']}")
    values = [r["can_fetch"] for r in rows]
    if permute_seed is not None:
        random.Random(permute_seed).shuffle(values)
    out = {}
    for r, v in zip(rows, values):
        if v not in ("true", "false"):
            continue  # a failure: never counted as allowed (the run has none)
        out[r["name"]] = {"rank": int(r["rank"]), "refused": v == "false"}
    return out


def load(data_dir, permute_seed=None, full=False):
    p = lambda k: input_path(k, data_dir)  # noqa: E731
    names = load_names(p("names"), permute_seed)
    ref = Reference(() if full else (r["name"] for r in read_csv(p("reference"))))
    wd = read_csv(p("wikidata"))
    hq = {r["domain"]: hq_first(r["wd_p159_country_label"]) for r in wd}
    news = set()
    for r in wd:
        labels = {s for part in (r["wd_p31_label"] or "").split(";") for s in part.split("|") if s}
        if any(rs.NEWS.search(lab) and not rs.NOT_NEWS.search(lab) for lab in labels):
            news.add(r["domain"])
    for r in read_csv(p("curlie")):
        if r["cl_match_kind"] == "root" and any(rs.CNEWS & set(x.split("/")) for x in (r["cl_cats"] or "").split(";")):
            news.add(r["domain"])
    haiku_rows = read_csv(p("haiku"))
    haiku = {r["domain"] for r in haiku_rows if r["news_publisher_haiku"] == "yes"}
    sector = {r["domain"]: r["site_type_haiku"] or "unknown" for r in haiku_rows}
    deal_rows, site_rows = read_csv(p("deals")), read_csv(p("deal_sites"))
    exposed, other, anthropic = exposure(deal_rows, site_rows)
    exposed_lic, _, _ = exposure(deal_rows, site_rows, kinds=("license",))
    frame_dir = os.path.dirname(p("cases"))
    classes, _, _ = dc.frame(frame_dir)
    lit_clusters = litigant_clusters(classes, read_csv(p("cases")))
    links = [(s["registrable_root"].strip().lower(), "D:" + s["owner"]) for s in site_rows]
    lit_roots = set()
    for s in read_csv(p("dispute_sites")):
        if s["registrable_root"]:
            links.append((s["registrable_root"], "C:" + s["owner_cluster"]))
            if s["owner_cluster"] in lit_clusters:
                lit_roots.add(s["registrable_root"])
    for s in read_csv(p("dispute_exclusions")):
        links.append((s["root"], "C:" + s["owner_cluster"]))
        if s["owner_cluster"] in lit_clusters:
            lit_roots.add(s["root"])
    for r in read_csv(p("families")):
        links += [(r["domain"], r["family_wd"]), (r["domain"], r["family_label"])]
    with open(p("optout"), encoding="utf-8", newline="") as f:
        ledger_rows = list(csv.reader(f))[3:]
    optout, optout_later = optout_roots(ledger_rows)
    ledger_roots = {d.strip().lower() for r in read_csv(p("ledger")) for d in r["main_domains"].split(";") if d.strip()}
    ctx = Context(names, ref, hq, links, exposed, other, anthropic, lit_roots, optout & set(names))
    if full:  # counted now, but a sample name next to its answer in a README trips the doc-leak gate
        ctx.hide = Reference(r["name"] for r in read_csv(p("reference")))
    extra = {"news": news & set(names), "haiku": haiku & set(names), "sector": sector, "exposed_lic": exposed_lic,
             "optout_later": optout_later & set(names), "ledger_roots": ledger_roots,
             "deal_rows": deal_rows, "site_rows": site_rows}
    return ctx, extra


# ---------------------------------------------------------------- run

class Runner:
    def __init__(self, ctx, resamples=RESAMPLES):
        self.ctx, self.resamples, self.benches = ctx, resamples, {}

    def bench(self, cmp_rows, mode):
        key = (mode, tuple((x["root"], x["family"]) for x in cmp_rows))
        if key not in self.benches:
            self.benches[key] = Bench(cmp_rows, mode, self.resamples)
        return self.benches[key]

    def pair(self, exp_rows, cmp_rows, strict=False, boot=True):
        """Primary-strata and companion-strata estimates for one design."""
        out = {}
        for label, mode in (("primary", "strict" if strict else "primary"),
                            ("companion", "strict_companion" if strict else "companion")):
            b = self.bench(cmp_rows, mode)
            out[label], _, _ = analyse(exp_rows, b, MODES[mode][2], boot, self.resamples)
        return out


def variants(run, ctx, extra, universe):
    v = {}
    exp_all = ctx.exposed

    def design(**kw):
        e, c, _ = arms(ctx, universe, **kw)
        return e, c

    partners = sorted({p for r, e in exp_all.items() for p in e["partners"]})
    by_partner = {}
    for p in partners:
        e, c = design(keep=lambda r, p=p: p in exp_all[r]["partners"])
        if e:
            by_partner[p] = run.pair(e, c)
    v["1_by_partner"] = by_partner
    v["2_openai_only"] = run.pair(*design(keep=lambda r: exp_all[r]["partners"] == {"OpenAI"}))
    v["3_one_partner"] = run.pair(*design(keep=lambda r: len(exp_all[r]["partners"]) == 1))
    v["3_two_or_more_partners"] = run.pair(*design(keep=lambda r: len(exp_all[r]["partners"]) >= 2))
    v["4_license_only"] = run.pair(*design(keep=lambda r: r in extra["exposed_lic"]))
    lit_fams = {fam_of(ctx.fam, r) for r in ctx.litigant_roots}
    v["5_without_litigants"] = run.pair(*design(drop_fams=frozenset(lit_fams)))
    v["6_without_optout"] = run.pair(*design(drop_roots=frozenset(ctx.optout)))
    v["7_named_title"] = run.pair(*design(keep=lambda r: exp_all[r]["named"]))
    v["7_named_title_wd_label_families"] = run.pair(*design(keep=lambda r: exp_all[r]["named"], sources=("W", "L")))
    hu = extra["haiku"]
    e, c, _ = arms(ctx, hu)
    v["8_haiku_universe"] = run.pair(e, c)
    v["9_strict_no_ladder"] = run.pair(*design(), strict=True)
    other_fams = {fam_of(ctx.fam, r) for r in ctx.other}
    v["10_other_deal_families_out_of_comparison"] = run.pair(*design(cmp_drop_fams=frozenset(other_fams)))
    ledger = extra["ledger_roots"]
    ledger_fams = {fam_of(ctx.fam, r) for r in ledger}
    v["11_out_of_ledger_holdout"] = run.pair(*design(
        keep=lambda r: r not in ledger and fam_of(ctx.fam, r) not in ledger_fams))
    return v


def posthoc_sources(value, out):
    """POST HOC option check: upper-case letters from DCWL, and never the frozen run's folder."""
    if not value:
        return None
    src = value.strip().upper()
    if not src or not set(src) <= set("DCWL"):
        sys.exit(f"--posthoc-family-sources must be letters from DCWL, got {value!r}")
    if os.path.normpath(out).rstrip("/").endswith(os.path.join("study", "deal-comparison")):
        sys.exit("a POST HOC run may not write into the frozen run's folder")
    return tuple(src)


def full_out(full, out):
    """--full-100k never writes into the frozen run's folder, nor over any run that is not a full-100k one."""
    if not full:
        return False
    real = os.path.realpath(out)
    if real == os.path.realpath(STUDY):
        sys.exit("a --full-100k run may not write into the frozen run's folder")
    prior = os.path.join(real, "results.json")
    if os.path.exists(prior):
        with open(prior, encoding="utf-8") as f:
            if "FULL 100k" not in json.load(f).get("outcome", ""):
                sys.exit(f"{out} holds a run that is not a full-100k one; choose another folder")
    return True


def run(a):
    src = posthoc_sources(a.posthoc_family_sources, a.out)
    full = full_out(getattr(a, "full_100k", False), a.out)
    verify(a.data_dir)
    permuted = a.permute_seed is not None
    tag = f"PERMUTED (seed {a.permute_seed})" if permuted else "real"
    ctx, extra = load(a.data_dir, a.permute_seed, full=full)
    if full:
        tag += ", FULL 100k (reference sample kept; the frozen plan drops it)"
    if src:
        # POST HOC (added 2026-12-05 after the real run; not in the frozen plan): rebuild the default
        # owner families from the named sources only, e.g. "DCW" leaves out label families, whose
        # brand-name links joined unrelated owners (findings.md, "Post hoc"). Variant 7's own
        # ("W", "L") families are not changed.
        ctx.fam = build_families(ctx.links, src)
        ctx._fams[("D", "C", "W", "L")] = ctx.fam
        tag += f", POST HOC families {''.join(src)} (variant 7b still uses W and L)"
    universe = extra["news"]
    out = compute(ctx, extra, universe, tag, permuted)
    write_outputs(a.out, *out, extra, tag, permuted)
    print(summary(out[0]))


def compute(ctx, extra, universe, tag, permuted, resamples=RESAMPLES):
    """Everything in results.json, plus what write_outputs needs for exposed-roots.csv."""
    runner = Runner(ctx, resamples)
    exp_rows, cmp_rows, dropped = arms(ctx, universe)
    results = {"outcome": tag + (": can_fetch shuffled over the real names; NOT a result" if permuted else ""),
               "run_id": RUN_ID, "cutoff": CUTOFF, "resamples": resamples, "seed": SEED}
    est = {}
    assigned = {}
    pers = {}
    for label, mode in (("primary", "primary"), ("companion", "companion")):
        b = runner.bench(cmp_rows, mode)
        est[label], assigned[label], pers[label] = analyse(exp_rows, b, True, True, resamples)
        est[label]["tipping_point"] = tipping(pers[label], b, est[label], resamples)
    results["primary"], results["companion"] = est["primary"], est["companion"]
    results["balance"] = balance(exp_rows, cmp_rows)
    results["concentration_top3_share"] = {k: est[k]["top3_owner_share"] for k in est}
    results["variants"] = variants(runner, ctx, extra, universe)
    results["overlap"] = overlap(ctx, universe, extra["news"])

    results["anthropic_cases"] = anthropic_cases(ctx, runner, cmp_rows, universe)
    anthro = {fam_of(ctx.fam, r) for r in ctx.anthropic}

    # Exposed roots outside the universe, by sector (descriptive).
    out_u = collections.defaultdict(lambda: {"roots": 0, "refused": 0, "owners": set()})
    not_in_100k = ref_out = 0
    for r in sorted(ctx.exposed):
        if r not in ctx.names:
            not_in_100k += 1
            continue
        f = fam_of(ctx.fam, r)
        if r in universe or f in anthro:
            continue
        if r in ctx.ref:
            ref_out += 1
            continue
        v = out_u[extra["sector"].get(r, "unknown")]
        v["roots"] += 1
        v["refused"] += ctx.names[r]["refused"]
        v["owners"].add(f)
    results["exposed_outside_universe"] = {
        "by_sector": {k: {**v, "owners": len(v["owners"])} for k, v in sorted(out_u.items())},
        "exposed_roots_not_in_100k": not_in_100k, "reference_names_dropped": ref_out}
    in_universe_ref = sum(1 for r in universe if r in ctx.ref)
    after = sum(1 for r in universe if r in ctx.names and r not in ctx.ref and fam_of(ctx.fam, r) not in anthro)
    results["notes"] = {
        "universe_news_like_before_exclusions": len(universe), "universe_haiku_before_exclusions": len(extra["haiku"]),
        "universe_news_like_after_anthropic_and_reference_exclusions": after,
        "exposed_roots_in_frame": len(ctx.exposed), "other_deal_roots_in_frame": len(ctx.other),
        "anthropic_deal_roots_in_frame": len(ctx.anthropic),
        "reference_names_dropped": {"exposed_arm": dropped["exposed"], "comparison_arm": dropped["comparison"],
                                    "news_like_universe_total": in_universe_ref},
        "optout_roots_in_100k": len(ctx.optout), "optout_later_or_undated_only_in_100k": len(extra["optout_later"]),
        "litigant_roots": len(ctx.litigant_roots), "joined_after_cutoff_recorded": len(JOINED_AFTER),
    }
    return results, exp_rows, assigned, runner, cmp_rows


def summary(results):
    keys = ("roots", "owners", "observed", "expected", "oe_site", "ci_site", "oe_owner", "ci_owner", "reading")
    return json.dumps({k: {kk: results[k].get(kk, "n/a") for kk in keys} for k in ("primary", "companion")}, indent=1)


def anthropic_cases(ctx, runner, cmp_rows, universe):
    """Anthropic-deal families: descriptive cases, never an estimate (no expected sum, no O/E).
    Each root with its cell's comparison rate, or "unsupported"; reference roots withheld, counted."""
    anthro = {fam_of(ctx.fam, r) for r in ctx.anthropic}
    lit_fams = {fam_of(ctx.fam, r) for r in ctx.litigant_roots}
    cases, withheld, hidden = [], 0, []
    for r in sorted(ctx.names):
        f = fam_of(ctx.fam, r)
        if f not in anthro:
            continue
        if r in ctx.ref:
            withheld += 1
            continue
        x = make_row(ctx, r, f, lit_fams)
        row = {"family": f, "root": r, "rank": x["rank"], "news_like": r in universe, "refused": x["refused"]}
        for label, mode in (("primary", "primary"), ("companion", "companion")):
            b = runner.bench(cmp_rows, mode)
            got = b.assign(cell_of(x, mode), True)
            row[label + "_cell"] = "/".join(map(str, cell_of(x, mode)))
            row[label + "_comparison_rate"] = round(b.rate(got[1]), 4) if got else "unsupported"
        (hidden if r in ctx.hide else cases).append(row)
    every = cases + hidden
    out = {"families": len(anthro), "roots": len(every), "refused": sum(c["refused"] for c in every),
           "news_like_roots": sum(c["news_like"] for c in every),
           "news_like_refused": sum(c["refused"] for c in every if c["news_like"]),
           "reference_names_withheld": withheld, "cases": cases}
    if hidden:  # --full-100k only: counted above, not listed
        out["reference_names_counted_not_listed"] = len(hidden)
    return out


HOST = re.compile(r"[a-z0-9][a-z0-9.-]*\.[a-z]{2,}")


def reference_hits(text, ref):
    """Hosts in text that are reference-sample names or their www./subdomain/parent forms."""
    return sorted({h for h in HOST.findall(text.lower()) if h in ref})


def write_outputs(out, results, exp_rows, assigned, runner, cmp_rows, extra, tag, permuted):
    ctx = runner.ctx
    text = json.dumps(results, indent=1, sort_keys=True) + "\n"
    if reference_hits(text, ctx.ref):
        sys.exit("results.json would name a reference-sample root; nothing written")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "results.json"), "w", encoding="utf-8") as f:
        f.write(text)
    refused_col = "refused_PERMUTED" if permuted else "refused"
    cols = ["outcome", "owner", "root", "rank", "band", "region", "litigant", "optout", "partners", "kinds",
            "named_title", "in_ledger_family", refused_col, "primary_pool", "primary_expected",
            "companion_pool", "companion_expected"]
    ledger = extra["ledger_roots"]
    ledger_fams = {fam_of(ctx.fam, r) for r in ledger}
    benches = {m: runner.bench(cmp_rows, m) for m in ("primary", "companion")}
    with open(os.path.join(out, "exposed-roots.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for i, x in enumerate(exp_rows):
            if x["root"] in ctx.ref or reference_hits(x["owner"], ctx.ref):  # arms() drops them; a guard
                continue
            e = ctx.exposed[x["root"]]
            row = [tag, x["owner"], x["root"], x["rank"], x["band4"], x["region"], str(x["lit"]).lower(),
                   str(x["opt"]).lower(), ";".join(sorted(e["partners"])), ";".join(sorted(e["kinds"])),
                   str(e["named"]).lower(),
                   str(x["root"] in ledger or x["owner"] in ledger_fams).lower(), str(x["refused"]).lower()]
            for m in ("primary", "companion"):
                a = assigned[m][i]
                row += (["/".join(map(str, a[1])), round(benches[m].rate(a[1]), 4)] if a else ["unsupported", ""])
            w.writerow(row)
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(results, tag, permuted))


# ---------------------------------------------------------------- README

def fmt_ci(ci):
    return f"{ci[0]:.2f} to {ci[1]:.2f}" if ci else "n/a"


def fmt(x):
    return "n/a" if x is None else f"{x:.2f}" if isinstance(x, float) else str(x)


def est_row(name, r):
    return (f"| {name} | {r['roots']} | {r['owners']} | {r['observed']} | {r['expected']:.1f} | {fmt(r['oe_site'])} "
            f"({fmt_ci(r.get('ci_site'))}) | {fmt(r['oe_owner'])} ({fmt_ci(r.get('ci_owner'))}) | {r['reading']} |")


EST_HEAD = ("| estimate | roots | owners | O | E | O/E per site (95%) | O/E per owner (95%) | reading |\n"
            "|---|---|---|---|---|---|---|---|\n")


def readme(res, tag, permuted):
    p, c = res["primary"], res["companion"]
    lines = []
    title = "Deal comparison: PERMUTED dry run (not a result)" if permuted else "Deal comparison: results"
    lines += [f"# {title}", "", f"Outcome: **{tag}**. Run `{res['run_id']}`, cutoff {res['cutoff']}, "
              f"{res['resamples']} resamples, seed {res['seed']}. Plan: `plan.md`; script: "
              "`scripts/deal_comparison.py`; every figure below is read from `results.json`.", ""]
    if permuted:
        lines += ["**PERMUTED**: can_fetch was shuffled over the real names before anything used it. These "
                  "tables test the pipeline only; they say nothing about the list.", ""]
    lines += ["## Primary and companion", "", "Per site is domain-weighted: large portfolios weigh more.", "",
              EST_HEAD + est_row("primary (band x region x litigant x opt-out, ladder)", p) + "\n"
              + est_row("companion (band x region, ladder)", c), ""]
    for name, r in (("primary", p), ("companion", c)):
        u = r["unsupported"]
        lines.append(f"- {name}: {r['exposed_roots_all']} exposed roots in {r['exposed_owners_all']} owners; "
                     f"unsupported {u['roots']} roots ({u['owners']} owners, {u['refused']} refused); "
                     f"pools used (roots by ladder level 0/1/2): {r['pool_level_roots']['0']}/"
                     f"{r['pool_level_roots']['1']}/{r['pool_level_roots']['2']}; comparison {r['comparison_roots']} "
                     f"roots in {r['comparison_families']} families; top-3 owner share {fmt(r['top3_owner_share'])}; "
                     f"owner-ratio mean (diagnostic) {fmt(r['owner_ratio_mean_diagnostic'])}, "
                     f"{r['owners_zero_expected']} owners with E = 0 left out; resamples left out: "
                     f"{r.get('resamples_zero_expected_site', 0)} (E = 0, per site), "
                     f"{r.get('resamples_zero_expected_owner', 0)} (per owner), {r.get('resamples_no_pool', 0)} (no pool).")
    lines.append("")
    lines += ["## Tipping point", ""]
    for name, r in (("primary", p), ("companion", c)):
        t = r["tipping_point"]
        d = t["without_top15_multi_root"]
        lines.append(f"- {name}: k* = {fmt(t['k_star'])}{' (' + t['note'] + ')' if t.get('note') else ''}; without the "
                     f"{d['owners_dropped']} multi-root owners with the largest positive contribution: O/E per site "
                     f"{fmt(d['oe_site'])} ({fmt_ci(d.get('ci_site'))}), per owner {fmt(d['oe_owner'])} "
                     f"({fmt_ci(d.get('ci_owner'))}), {d['reading']}.")
    lines += ["", "## Variants", "", "Each row: primary strata, then companion strata.", "", EST_HEAD.rstrip("\n")]
    for key, val in res["variants"].items():
        if key == "1_by_partner":
            for partner, pr in val.items():
                lines.append(est_row(f"1 partner {partner}", pr["primary"]))
                lines.append(est_row(f"1 partner {partner} (companion)", pr["companion"]))
        else:
            lines.append(est_row(key, val["primary"]))
            lines.append(est_row(key + " (companion)", val["companion"]))
    lines += ["", "## Balance (exposed against comparison; roots and owners)", ""]
    for dim, rows in res["balance"].items():
        lines += [f"**{dim}**", "", "| value | exposed roots | exposed owners | comparison roots | comparison families |",
                  "|---|---|---|---|---|"]
        lines += [f"| {k} | {v['exposed_roots']} | {v['exposed_owners']} | {v['comparison_roots']} | "
                  f"{v['comparison_families']} |" for k, v in rows.items()]
        lines.append("")
    lines += ["## Overlap table (descriptive)", "", "Expected from three-band x region rates over all universe roots; "
              "`small` marks cells under 10 roots.", "",
              "| deal | litigant | opt-out | owner size | roots | O | E | O/E | small |", "|---|---|---|---|---|---|---|---|---|"]
    lines += [f"| {r['deal']} | {r['litigant']} | {r['optout']} | {r['owner_size']} | {r['roots']} | {r['refused']} | "
              f"{r['expected']:.1f} | {fmt(r['oe'])} | {'yes' if r['small'] else ''} |" for r in res["overlap"]]
    a = res["anthropic_cases"]
    lines += ["", "## Anthropic-deal families (descriptive, no estimate)", "",
              f"{a['families']} families, {a['roots']} roots in the 100k ({a['refused']} with can_fetch false"
              f"{' under the permutation' if permuted else ''}); news-like {a['news_like_roots']} roots "
              f"({a['news_like_refused']} with can_fetch false); {a['reference_names_withheld']} reference-sample "
              "roots withheld"
              + (f"; {a['reference_names_counted_not_listed']} reference-sample roots counted but not listed"
                 if a.get("reference_names_counted_not_listed") else "")
              + ". Each root beside the comparison rate of its cell (no sum, no O/E):", "",
              f"| family | root | rank | news-like | can_fetch false{' (PERMUTED)' if permuted else ''} | "
              "primary cell rate | companion cell rate |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {c['family']} | {c['root']} | {c['rank']} | {'yes' if c['news_like'] else 'no'} | "
              f"{'yes' if c['refused'] else 'no'} | {fmt(c['primary_comparison_rate'])} | "
              f"{fmt(c['companion_comparison_rate'])} |" for c in a["cases"]]
    lines.append("")
    o = res["exposed_outside_universe"]
    lines += ["## Exposed roots outside the universe (descriptive)", "", "| sector (Haiku, name-only) | roots | owners | O |",
              "|---|---|---|---|"]
    lines += [f"| {k} | {v['roots']} | {v['owners']} | {v['refused']} |" for k, v in o["by_sector"].items()]
    lines += ["", f"Exposed frame roots not in the 100k: {o['exposed_roots_not_in_100k']}.", ""]
    n = res["notes"]
    lines += ["## Notes", "",
              f"- Universe (news-like, model-free): {n['universe_news_like_before_exclusions']} roots in the 100k "
              f"before the Anthropic-family and reference-sample exclusions, "
              f"{n['universe_news_like_after_anthropic_and_reference_exclusions']} after; Haiku universe "
              f"{n['universe_haiku_before_exclusions']} before exclusions.",
              f"- Reference-sample names dropped after the family exclusions: {n['reference_names_dropped']['exposed_arm']} "
              f"from the exposed arm, {n['reference_names_dropped']['comparison_arm']} from the comparison arm "
              f"({n['reference_names_dropped']['news_like_universe_total']} in the news-like universe). Never listed.",
              f"- Opt-out roots in the 100k (notice on or before the cutoff): {n['optout_roots_in_100k']}; only in later "
              f"or undated notices: {n['optout_later_or_undated_only_in_100k']} (not used).",
              f"- Frame: {n['exposed_roots_in_frame']} exposed roots, {n['other_deal_roots_in_frame']} other deal roots "
              f"(later, undated or data-kind only), {n['anthropic_deal_roots_in_frame']} Anthropic-deal roots.", "",
              "## Paragraph for the paper", "", "TODO: written after the real run, from the tables above"
              + (" (never from this dry run)." if permuted else "."), ""]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--data-dir", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--permute-seed", type=int)
    r.add_argument("--posthoc-family-sources", help="POST HOC: family sources, e.g. DCW (not the frozen plan)")
    r.add_argument("--full-100k", action="store_true",
                   help="keep the reference sample (final numbers pass; not the frozen plan)")
    r.set_defaults(func=run)
    m = sub.add_parser("manifest")
    m.add_argument("--data-dir", required=True)
    m.add_argument("--force", action="store_true", help="overwrite an existing manifest")
    m.set_defaults(func=lambda a: write_manifest(a.data_dir, force=a.force))
    a = p.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main()
