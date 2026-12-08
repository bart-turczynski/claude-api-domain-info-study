"""The news vs other refusal contrast, measured against the human reference labels
(paper claim W01; study/news-correction.md).

The paper's headline contrast uses the probe's model-free "news-like" signal (S: a
Wikidata news/media P31 label or a Curlie News path on a root listing). The reference
sample (study/reference/) was drawn in strata of the refusal R (every
refused name, whatever its S), allowed and S, and allowed and not S (8 rank x
recognition cells), and labelled blind to R and S. R and S are known for every name, so
the contrast in terms of the human label H needs no misclassification model: each
population total of H names is estimated stratum by stratum.

Strata. The refused stratum is split by S (post-stratified): S is known for all 1,692
refused names, and the 150 drawn refused names were a simple random sample of them, so
within each part they are a simple random sample of that part. That gives 11 strata:
refused/news-like, refused/other, news (allowed, S) and the 8 allowed-other cells.

Estimates. Per stratum, the H total is N * k / n (k sampled H names of n). Quantities
(the refusal rate among H names and among the rest, their ratio, the share of refusals
that are H, and the sensitivity, specificity and positive predictive value of S) are
ratios of those totals.

Intervals. Codex review of 2026-12-05: a stratified
bootstrap or Taylor variance collapses to zero in a cell with no sampled H name, hiding
how many the metadata may miss. Instead, each stratum's H total gets an exact
hypergeometric interval (sampling without replacement), at level 1 - 0.05/11 so that all
11 hold at once with at least 95% (Bonferroni); every reported quantity's interval is its
minimum and maximum over that box, so all of them hold together at 95% or more. This is
conservative. Every quantity, the rate ratio included, rises or falls with each stratum
total, so its range over the box is its range over the box's corners. Quantities that
read only the two refused strata (refused H names, the share of refusals that are H, and
the news-like sensitivity and predictive value among refused names) take their bounds
from those two strata alone, at 1 - 0.05/2 each: 95% or more for each such quantity on
its own. Names whose label is unknown (publisher unknown; for the site-type definitions
also site type unknown, unavailable or ambiguous) count as not H in the estimate and at
each total's lower limit, and as H at its upper limit.

Definitions of H: "publisher" (news_publisher = yes); "publisher_or_editorial" (also
site_type editorial: lifestyle, hobby and review magazines); "media_broad" (also
site_type entertainment: TV networks, streaming, games, sport).

Every figure is given twice: with all 400 names, and without the names whose
domain_info answer appears in the tracked docs (study/reference/answer-seen-in-docs.csv);
the remaining names of a stratum then stand for its whole population.

The outputs name no sample name: only stratum-level counts.

Reporting groups (study/labels.md, "Reporting groups"): news publishers
(by news_scope), broadcasters, magazines and other, first match wins in that order
(group_of). Broadcasters come from a fixed tag (study/news-correction.md, "Broadcaster
tag"): the `broadcasters` subcommand applies it to the sample names whose site type is
editorial or entertainment, from Wikidata P31 labels, then Curlie root paths, then the
stored homepage title and description, and writes study/reference/broadcasters.csv (names
and the tag only; no answer, stratum or can_fetch). `run` reads that file; `check` also
verifies it is current. The share of refusals in each group is post-stratified over the two
refused strata exactly as the other refused-only quantities (exact bounds at 1 - 0.05/2
per stratum; a name whose group its missing answers leave open counts towards a group at
the upper limit and away from it at the lower).

Audience regions (study/news-correction.md, "Audience regions"): US, EU, other
national or regional, broad, unknown, from the final audience columns (region_of). For each
region, its share of refusals (as the group shares), and the make-up of its refusals by
reporting group: A / (A + B) over the two refused strata, A in region and group and B in
region and not; the four stratum totals get exact bounds at 1 - 0.05/4 each (Bonferroni over
those four), and the ratio, monotone in each, takes its range over that box: 95% or more for
each figure on its own (region_makeup). This is the make-up of refusals, not a rate.

Usage (stdlib only), from the repository root:
  python3 -I scripts/news_correction.py broadcasters
      -> study/reference/broadcasters.csv
  python3 -I scripts/news_correction.py run [--out study]
      -> <out>/news-correction.csv, <out>/news-correction-tables.md
  python3 -I scripts/news_correction.py check
      -> fails unless the committed outputs, and broadcasters.csv, are what the script
         writes now
Reads data/derived/ (the sample's inputs; each is checked against sample.json's sha256)
and, for the broadcaster tag, data/raw/reference-homepages-20261124/fetch.jsonl (checked
against the tracked .sha256).
"""
import argparse
import csv
import hashlib
import io
import itertools
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import reference_sample as rs  # noqa: E402  (INPUTS, NEWS, NOT_NEWS, CNEWS: the probe's signal)

REF = os.path.join(ROOT, "study", "reference")
OUT = os.path.join(ROOT, "study")
ALPHA = 0.05
DEFINITIONS = {
    "publisher": "news_publisher = yes",
    "publisher_or_editorial": "news_publisher = yes, or site_type editorial",
    "media_broad": "news_publisher = yes, or site_type editorial or entertainment",
}
VARIANTS = {"all": "all 400 names", "no_leak": "without the names flagged in answer-seen-in-docs.csv"}
REFUSED_S, REFUSED_NOT_S = "refused/news-like", "refused/other"
CSV_COLS = ["definition", "variant", "quantity", "estimate", "low", "high"]
QUANTITIES = [
    ("h_names", "H names in the list"),
    ("h_refused", "refused H names (*)"),
    ("rate_h", "refusal rate, H names"),
    ("rate_not_h", "refusal rate, other names"),
    ("rate_ratio", "rate ratio, H / other"),
    ("share_h_of_refused", "share of refusals that are H (*)"),
    ("sensitivity_s", "sensitivity of news-like (share of H names it flags)"),
    ("sensitivity_s_refused", "sensitivity of news-like, refused H names (*)"),
    ("sensitivity_s_allowed", "sensitivity of news-like, allowed H names"),
    ("specificity_s", "specificity of news-like"),
    ("ppv_s", "news-like names that are H"),
    ("ppv_s_refused", "refused news-like names that are H (*)"),
    ("ppv_s_allowed", "allowed news-like names that are H"),
]
REFUSED_ONLY = {"h_refused", "share_h_of_refused", "sensitivity_s_refused", "ppv_s_refused"}
RATES = {"rate_h", "rate_not_h", "share_h_of_refused", "sensitivity_s", "sensitivity_s_refused",
         "sensitivity_s_allowed", "specificity_s", "ppv_s", "ppv_s_refused", "ppv_s_allowed"}

# ---- reporting groups (study/labels.md, "Reporting groups")
SCOPES = ("general", "local", "specialist", "unknown")
PUBLISHER_CATS = tuple(f"publisher_{s}" for s in SCOPES)
CATEGORIES = PUBLISHER_CATS + ("broadcaster", "magazine", "other")
GROUPS = {   # reporting group -> the categories it holds; the order is the tables' order
    "news_and_media": frozenset(PUBLISHER_CATS + ("broadcaster", "magazine")),
    "publisher": frozenset(PUBLISHER_CATS),
    **{c: frozenset([c]) for c in CATEGORIES},
}
GROUP_LABELS = {
    "news_and_media": "news and media (publishers, broadcasters, magazines)",
    "publisher": "news publishers",
    "publisher_general": "news publishers: general",
    "publisher_local": "news publishers: local",
    "publisher_specialist": "news publishers: specialist (incl. sport, celebrity)",
    "publisher_unknown": "news publishers: scope unknown",
    "broadcaster": "broadcasters (TV and radio, not publishers)",
    "magazine": "magazines (editorial, not publishers)",
    "other": "other (incl. publisher unknown)",
}
SITE_NON_ANSWERS = ("unknown", "unavailable", "ambiguous")

# ---- audience regions (study/news-correction.md, "Audience regions")
EU27 = frozenset("at be bg cy cz de dk ee es fi fr gr hr hu ie it lt lu lv mt nl pl pt ro se si sk".split())
EU_REGIONS = frozenset(["eu", "benelux", "baltic"])     # named regions wholly inside the EU 27
REGIONS = ("us", "eu", "other", "broad", "unknown")       # the tables' order
REGION_LABELS = {"us": "US", "eu": "EU", "other": "other national or regional", "broad": "broad",
                 "unknown": "unknown"}
AUDIENCE_CLASSES = ("narrow", "regional", "broad", "unknown")

# ---- broadcaster tag (study/news-correction.md, "Broadcaster tag")
TAG_SCOPE = ("editorial", "entertainment")
BROADCASTERS = "broadcasters.csv"
BROADCASTER_COLS = ["name", "broadcaster", "source", "unresolved"]
HOMEPAGES = os.path.join("data", "raw", "reference-homepages-20261124")
WD_BROADCASTER = re.compile(
    r"\b(?:broadcaster|broadcast(?:ing)? (?:company|corporation|network|organi[sz]ation|station)"
    r"|(?:television|tv|radio) (?:station|channel|network|company)"
    r"|(?:specialty|cable|generalist|subscription|business|children's interest|general programming"
    r"|national broadcast) channel|all-news radio|public broadcasting)\b", re.I)
WD_NOT_BROADCASTER = {"web broadcaster"}
CURLIE_BROADCAST = frozenset([
    "Television", "TV", "Radio", "Radios", "Broadcasting", "Broadcasters", "International_Broadcasters",
    "Broadcasters_and_Channels", "Television_Stations", "Broadcast_Television", "Cable_Television",
    "Public_Radio", "National_Public_Radio", "Talk_Radio", "Radio_and_Television",
    "Fernsehen", "Rundfunk", "Hörfunk", "Fernsehen_und_Radio", "Televisión", "Televisione", "Televisão",
    "Rádio", "Emissoras", "Televisie", "Televisieomroepen", "Omroepen", "Telewizja", "Stacje_telewizyjne",
    "Televizija", "Radio_i_televizija", "Televizyon", "Televiziune", "Televize", "Televízia",
    "Televízne_stanice", "Televisi", "TV_og_radio", "TV_kanaler", "Radios_et_télévisions",
    "Телевидение", "Телевизии", "Радио", "電視", "電視台", "电视", "电视台", "衛星放送"])
CURLIE_PROGRAMME = frozenset([
    "Programs", "Programmes", "Shows", "Series", "Personalities", "Hosts", "Sendungen",
    "Fernsehsendungen", "Programmi", "Programas", "Передачи", "節目"])
HP_STRONG = re.compile(
    r"\b(?:tv|television|radio)[ -](?:channel|station|network)s?\b"
    r"|\bcha[iî]nes?\b[^|.]{0,40}\b(?:t[ée]l[ée]vision|tv\b)|\bkana[łl]\w*\s+telewizyjn"
    r"|\bfernsehsender\b|\bradiosender\b|\brundfunk|\bemisoras?\b|\bradiodifus|\b\d{2,3}[.,]\d\s?fm\b"
    r"|\bbroadcaster\b|телеканал|радиостанц|\bтв[ -]канал|电视台|電視台|放送局", re.I)
HP_WEAK = re.compile(
    r"\bbroadcast(?:ing|s)?\b|\btv\b|\btelevision\b|\bt[ée]l[ée]vision\b|\bradio\b|\bfernsehen\b"
    r"|\btelewizj|\bтелевиден|\bрадио\b|电视|電視|放送", re.I)


# ---------------------------------------------------------------- inputs

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path):
    old = csv.field_size_limit(1 << 30)     # Curlie's category lists run long
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    finally:
        csv.field_size_limit(old)


def pinned(root, meta, key):
    rel = rs.INPUTS[key]
    path = os.path.join(root, rel)
    if sha256_file(path) != meta["inputs"][key]["sha256"]:
        sys.exit(f"{rel}: sha256 differs from study/reference/sample.json; use the pinned input")
    return read_csv(path)


def population(root, meta):
    """(refused names, news-like names) over the whole list: the probe's S exactly as
    reference_sample.population() builds it, for refused names too."""
    refused = {r["name"] for r in pinned(root, meta, "domaininfo") if r["can_fetch"] == "false"}
    s = set()
    for r in pinned(root, meta, "wikidata_facts"):
        labels = {x for part in (r["wd_p31_label"] or "").split(";") for x in part.split("|") if x}
        if any(rs.NEWS.search(l) and not rs.NOT_NEWS.search(l) for l in labels):
            s.add(r["domain"])
    for r in pinned(root, meta, "curlie"):
        if r["cl_match_kind"] == "root" and any(
                rs.CNEWS & set(p.split("/")) for p in (r["cl_cats"] or "").split(";")):
            s.add(r["domain"])
    names = {r["name"] for r in pinned(root, meta, "domaininfo")}
    return refused, s & names, len(names)


def is_h(label, definition):
    pub = label["news_publisher_final"] == "yes"
    st = label["site_type_final"]
    if definition == "publisher":
        return pub
    if definition == "publisher_or_editorial":
        return pub or st == "editorial"
    if definition == "media_broad":
        return pub or st in ("editorial", "entertainment")
    raise ValueError(definition)


def is_unknown(label, definition):
    """Not H only for want of an answer."""
    if is_h(label, definition):
        return False
    if label["news_publisher_final"] == "unknown":
        return True
    return definition != "publisher" and label["site_type_final"] in ("unknown", "unavailable", "ambiguous")


def group_of(label, broadcaster):
    """The reporting category of a labelled name (labels.md, "Reporting groups"): one of
    CATEGORIES. First match wins: news publisher (by scope), broadcaster, magazine, other.
    A publisher whose answer is unknown goes to other. `broadcaster` is the tag (0/1)."""
    pub, site = label["news_publisher_final"], label["site_type_final"]
    if pub == "yes":
        scope = label.get("news_scope_final") or "unknown"
        return f"publisher_{scope}" if scope in SCOPES else "publisher_unknown"
    if pub != "no":
        return "other"
    if broadcaster and site in TAG_SCOPE:
        return "broadcaster"
    return "magazine" if site == "editorial" else "other"


def possible_groups(label, broadcaster):
    """Every category the name could hold if its missing answers were known: a publisher
    of unknown scope could be any scope; an unknown publisher could be a publisher or what
    its site type gives; a site type of unknown, unavailable or ambiguous could hide a
    broadcaster or a magazine. Always holds group_of's answer."""
    pub, site = label["news_publisher_final"], label["site_type_final"]
    out = {group_of(label, broadcaster)}
    if pub == "yes":
        return set(PUBLISHER_CATS) if out == {"publisher_unknown"} else out
    if site in SITE_NON_ANSWERS:
        out |= {"broadcaster", "magazine", "other"}
    else:
        out.add(group_of(dict(label, news_publisher_final="no"), broadcaster))
    if pub != "no":
        out |= set(PUBLISHER_CATS)
    return out


def split_codes(field):
    return [x.strip().lower() for x in (field or "").split(";") if x.strip()]


def region_of(label):
    """The audience region of a labelled name (news-correction.md, "Audience regions"):
    one of REGIONS, first match wins. broad whatever its focus countries; unknown for
    class unknown (or missing), a narrow name with no country or a regional name with no
    region; us for narrow aimed at exactly us; eu for narrow whose every country is in
    the EU 27, or regional whose every named region is wholly EU (focus countries do not
    count); other for every other narrow or regional name (mixed EU and non-EU included)."""
    cls = label.get("audience_class_final") or "unknown"
    if cls not in AUDIENCE_CLASSES:
        raise ValueError(f"audience class {cls!r}")
    countries = split_codes(label.get("audience_countries_final"))
    regions = split_codes(label.get("audience_region_final"))
    if cls == "broad":
        return "broad"
    if cls == "unknown" or (cls == "narrow" and not countries) or (cls == "regional" and not regions):
        return "unknown"
    if cls == "narrow":
        if countries == ["us"]:
            return "us"
        return "eu" if all(c in EU27 for c in countries) else "other"
    return "eu" if all(r in EU_REGIONS for r in regions) else "other"


# ---------------------------------------------------------------- broadcaster tag

def p31_labels(field):
    return {x for part in (field or "").split(";") for x in part.split("|") if x}


def wd_broadcaster(field):
    """True when a Wikidata P31 label of the name (any item) names a broadcaster."""
    return any(WD_BROADCASTER.search(l) and l.strip().lower() not in WD_NOT_BROADCASTER
               for l in p31_labels(field))


def curlie_broadcaster(cats):
    """"yes" when a root path has a TV or radio segment not followed by a programme or
    person segment; "programme" when every such path is a programme or person path;
    None when no path has a TV or radio segment (silent)."""
    programme = False
    for path in (cats or "").split(";"):
        segs = path.split("/")
        hits = [i for i, s in enumerate(segs) if s in CURLIE_BROADCAST]
        if not hits:
            continue
        if CURLIE_PROGRAMME & set(segs[hits[0] + 1:]):
            programme = True
            continue
        return "yes"
    return "programme" if programme else None


def homepage_broadcaster(rec):
    """"strong", "weak" or None, from the stored title and description."""
    text = " ".join(x for x in ((rec or {}).get("title") or "", (rec or {}).get("description") or "") if x)
    if HP_STRONG.search(text):
        return "strong"
    if HP_WEAK.search(text):
        return "weak"
    return None


def tag(p31, cats, rec):
    """(broadcaster 0/1, source, unresolved 0/1): the first source that speaks settles it."""
    if wd_broadcaster(p31):
        return 1, "wikidata", 0
    c = curlie_broadcaster(cats)
    if c == "yes":
        return 1, "curlie", 0
    if c == "programme":
        return 0, "curlie", 1
    h = homepage_broadcaster(rec)
    if h == "strong":
        return 1, "homepage", 0
    if h == "weak":
        return 0, "homepage", 1
    return 0, "none", 0


def homepages(root):
    """The stored homepage fetch, latest record per name, checked against the tracked sha256."""
    raw = os.path.join(root, HOMEPAGES)
    rel = os.path.basename(raw) + "/fetch.jsonl"
    want = None
    with open(raw + ".sha256", encoding="utf-8") as f:
        for line in f:
            h, _, p = line.strip().partition("  ")
            if p == rel:
                want = h
    if want is None or sha256_file(os.path.join(raw, "fetch.jsonl")) != want:
        sys.exit(f"{HOMEPAGES}/fetch.jsonl: sha256 differs from {HOMEPAGES}.sha256")
    out = {}
    with open(os.path.join(raw, "fetch.jsonl"), encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                out[rec["name"]] = rec              # a later record (refetch) replaces an earlier one
    return out


def tag_scope(ref):
    return sorted(r["name"] for r in read_csv(os.path.join(ref, "labels-final.csv"))
                  if r["site_type_final"] in TAG_SCOPE)


def broadcaster_rows(ref=REF, root=ROOT):
    """[[name, broadcaster, source, unresolved]] for every sample name in scope, by name."""
    with open(os.path.join(ref, "sample.json"), encoding="utf-8") as f:
        meta = json.load(f)
    names = tag_scope(ref)
    want = set(names)
    p31, cats = {}, {}
    for r in pinned(root, meta, "wikidata_facts"):
        if r["domain"] in want:
            p31[r["domain"]] = ";".join(x for x in (p31.get(r["domain"]), r["wd_p31_label"]) if x)
    for r in pinned(root, meta, "curlie"):
        if r["domain"] in want and r["cl_match_kind"] == "root":
            cats[r["domain"]] = ";".join(x for x in (cats.get(r["domain"]), r["cl_cats"]) if x)
    fetch = homepages(root)
    return [[n, *tag(p31.get(n), cats.get(n), fetch.get(n))] for n in names]


def broadcasters_text(ref=REF, root=ROOT):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(BROADCASTER_COLS)
    w.writerows(broadcaster_rows(ref, root))
    return buf.getvalue()


def load_tags(ref):
    """{name: 0/1} from the stored broadcasters.csv; it must cover exactly the names in scope."""
    path = os.path.join(ref, BROADCASTERS)
    if not os.path.exists(path):
        sys.exit(f"{BROADCASTERS} is missing; run `broadcasters` first")
    tags = {r["name"]: r["broadcaster"] == "1" for r in read_csv(path)}
    if set(tags) != set(tag_scope(ref)):
        sys.exit(f"{BROADCASTERS} does not hold exactly the names in scope; rerun `broadcasters`")
    return tags


def load(ref=REF, root=ROOT):
    """The design: {stratum: {"N", "refused", "s", "members": [label rows with "leak"]}},
    plus the list's size. Fails unless the sample files and the pinned inputs agree."""
    with open(os.path.join(ref, "sample.json"), encoding="utf-8") as f:
        meta = json.load(f)
    sample = read_csv(os.path.join(ref, "sample.csv"))
    labels = {r["name"]: r for r in read_csv(os.path.join(ref, "labels-final.csv"))}
    leaks = {r["name"]: r["answer_seen_in_docs"] for r in read_csv(os.path.join(ref, "answer-seen-in-docs.csv"))}
    tags = load_tags(ref)
    names = [r["name"] for r in sample]
    for what, have in (("labels-final.csv", labels), ("answer-seen-in-docs.csv", leaks)):
        if set(have) != set(names):
            sys.exit(f"{what} does not hold exactly the sample's names")
    refused, s_names, size = population(root, meta)
    design = {
        REFUSED_S: {"N": len(refused & s_names), "refused": True, "s": True, "members": []},
        REFUSED_NOT_S: {"N": len(refused - s_names), "refused": True, "s": False, "members": []},
    }
    for r in sample:
        n = r["name"]
        if (r["stratum"] == "refused") != (n in refused):
            sys.exit("sample.csv's refused stratum disagrees with the pinned domain_info answers")
        if r["stratum"] == "refused":
            cell = REFUSED_S if n in s_names else REFUSED_NOT_S
        else:
            if (r["stratum"] == "news") != (n in s_names):
                sys.exit("sample.csv's news stratum disagrees with the pinned news-like signal")
            cell = r["cell"]
            design.setdefault(cell, {"N": int(r["population"]), "refused": False,
                                     "s": r["stratum"] == "news", "members": []})
        design[cell]["members"].append(dict(labels[n], leak=leaks[n] == "1", broadcaster=tags.get(n, False)))
    if sum(d["N"] for d in design.values()) != size:
        sys.exit("the strata's populations do not add up to the list")
    return design, size


# ---------------------------------------------------------------- exact bounds

def log_comb(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def hyper_cdf(x, N, M, n):
    """P(X <= x) for X hypergeometric: n drawn from N holding M successes."""
    lo, hi = max(0, n - (N - M)), min(n, M)
    if x < lo:
        return 0.0
    if x >= hi:
        return 1.0
    den = log_comb(N, n)
    return min(1.0, sum(math.exp(log_comb(M, i) + log_comb(N - M, n - i) - den) for i in range(lo, x + 1)))


def hyper_bounds(N, n, k_low, k_high, alpha):
    """Exact two-sided interval for M, the successes in a population of N, from n drawn
    without replacement: the lower limit uses k_low observed, the upper k_high (unknown
    labels counted against each end). Each tail at alpha/2."""
    def lower():
        if k_low == 0:
            return 0
        lo, hi = k_low, N - (n - k_low)          # P(X >= k_low | M) rises with M
        while lo < hi:
            mid = (lo + hi) // 2
            if 1 - hyper_cdf(k_low - 1, N, mid, n) > alpha / 2:
                hi = mid
            else:
                lo = mid + 1
        return lo

    def upper():
        if k_high == n:
            return N
        lo, hi = k_high, N - (n - k_high)        # P(X <= k_high | M) falls with M
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if hyper_cdf(k_high, N, mid, n) > alpha / 2:
                lo = mid
            else:
                hi = mid - 1
        return lo
    return lower(), upper()


# ---------------------------------------------------------------- estimates

def quantities(design, size, m):
    """Every quantity from the H totals m = {stratum: H names}."""
    def tot(refused=None, s=None):
        return sum(v for k, v in m.items()
                   if (refused is None or design[k]["refused"] == refused) and (s is None or design[k]["s"] == s))

    def pop(refused=None, s=None):
        return sum(d["N"] for d in design.values()
                   if (refused is None or d["refused"] == refused) and (s is None or d["s"] == s))

    def ratio(a, b):
        return a / b if b and not math.isnan(b) else float("nan")
    h, h_ref = tot(), tot(refused=True)
    n_ref, n_s = pop(refused=True), pop(s=True)
    return {
        "h_names": h,
        "h_refused": h_ref,
        "rate_h": ratio(h_ref, h),
        "rate_not_h": ratio(n_ref - h_ref, size - h),
        "rate_ratio": ratio(ratio(h_ref, h), ratio(n_ref - h_ref, size - h)),
        "share_h_of_refused": ratio(h_ref, n_ref),
        "sensitivity_s": ratio(tot(s=True), h),
        "sensitivity_s_refused": ratio(tot(refused=True, s=True), h_ref),
        "sensitivity_s_allowed": ratio(tot(refused=False, s=True), tot(refused=False)),
        "specificity_s": ratio(pop(s=False) - tot(s=False), size - h),
        "ppv_s": ratio(tot(s=True), n_s),
        "ppv_s_refused": ratio(tot(refused=True, s=True), pop(refused=True, s=True)),
        "ppv_s_allowed": ratio(tot(refused=False, s=True), pop(refused=False, s=True)),
    }


def counts(design, definition, variant):
    """{stratum: (N, n, k H, u unknown)} for the names a variant keeps."""
    out = {}
    for cell, d in design.items():
        kept = [r for r in d["members"] if variant == "all" or not r["leak"]]
        if not kept:
            sys.exit(f"stratum {cell} has no names left in variant {variant}")
        out[cell] = (d["N"], len(kept), sum(is_h(r, definition) for r in kept),
                     sum(is_unknown(r, definition) for r in kept))
    return out


def box_range(design, size, c, strata, alpha):
    """{quantity: (low, high)} over the box of exact bounds on `strata` (each at
    alpha / len(strata)); the other strata stay at their estimates."""
    a = alpha / len(strata)
    box = {k: hyper_bounds(N, n, x, x + u, a) if k in strata else (N * x / n,)
           for k, (N, n, x, u) in c.items()}
    keys = sorted(box)
    lo, hi = {}, {}
    for corner in itertools.product(*(box[k] for k in keys)):
        for q, x in quantities(design, size, dict(zip(keys, corner))).items():
            if not math.isnan(x):
                lo[q], hi[q] = min(lo.get(q, math.inf), x), max(hi.get(q, -math.inf), x)
    return lo, hi


def estimate(design, size, definition, variant):
    """{quantity: (estimate, low, high)}. Quantities that read only the refused strata
    get bounds from those two (95% each on its own); every other quantity's bounds come
    from all strata at once (95% or more for all of them together)."""
    c = counts(design, definition, variant)
    point = quantities(design, size, {k: N * x / n for k, (N, n, x, u) in c.items()})
    lo, hi = box_range(design, size, c, list(c), ALPHA)
    refused = [k for k in c if design[k]["refused"]]
    rlo, rhi = box_range(design, size, c, refused, ALPHA)
    out = {}
    for q in point:
        low, high = (rlo, rhi) if q in REFUSED_ONLY else (lo, hi)
        out[q] = (point[q], low.get(q, math.nan), high.get(q, math.nan))
    return out, c


def signal_contrast(design, size):
    """The paper's contrast on S, from the stratum populations (no sample)."""
    ref_s, ref_not = design[REFUSED_S]["N"], design[REFUSED_NOT_S]["N"]
    n_s = sum(d["N"] for d in design.values() if d["s"])
    n_ref = ref_s + ref_not
    return {"news_like": n_s, "refused_news_like": ref_s, "refused": n_ref,
            "rate_news_like": ref_s / n_s, "rate_other": ref_not / (size - n_s), "share": ref_s / n_ref}


def group_counts(design, group, variant):
    """{stratum: (N, n, x in the group, lowest, highest)} for the names a variant keeps:
    lowest counts the names that are in the group whatever their missing answers, highest
    those that could be."""
    cats = GROUPS[group]
    out = {}
    for cell, d in design.items():
        kept = [r for r in d["members"] if variant == "all" or not r["leak"]]
        if not kept:
            sys.exit(f"stratum {cell} has no names left in variant {variant}")
        poss = [possible_groups(r, r.get("broadcaster", False)) for r in kept]
        out[cell] = (d["N"], len(kept),
                     sum(group_of(r, r.get("broadcaster", False)) in cats for r in kept),
                     sum(p <= cats for p in poss), sum(bool(p & cats) for p in poss))
    return out


def group_shares(design, variant):
    """{group: (estimate, low, high)}: the share of refusals in each reporting group,
    post-stratified over the two refused strata. Like the other refused-only quantities,
    each stratum's total gets exact bounds at 1 - 0.05/2 (lower from the names surely in
    the group, upper from those possibly in it); the share is their sum over all refused
    names, so its bounds are the sums of the bounds."""
    refused = [k for k in design if design[k]["refused"]]
    n_ref = sum(design[k]["N"] for k in refused)
    a = ALPHA / len(refused)
    out = {}
    for g in GROUPS:
        c = group_counts(design, g, variant)
        est = lo = hi = 0.0
        for k in refused:
            N, n, x, k_lo, k_hi = c[k]
            b = hyper_bounds(N, n, k_lo, k_hi, a)
            est, lo, hi = est + N * x / n, lo + b[0], hi + b[1]
        out[g] = (est / n_ref, lo / n_ref, hi / n_ref)
    return out


def group_makeup(design, cells):
    """{category: {cell: sampled names}} plus the publisher-broadcasters, all names."""
    out = {c: {cell: 0 for cell in cells} for c in CATEGORIES + ("publisher_broadcaster",)}
    for cell in cells:
        for r in design[cell]["members"]:
            out[group_of(r, r.get("broadcaster", False))][cell] += 1
            if r["news_publisher_final"] == "yes" and r.get("broadcaster", False):
                out["publisher_broadcaster"][cell] += 1
    return out


def region_counts(design, region, group, variant):
    """{refused stratum: (N, n, r in the region, a, a_lo, a_hi, b_lo, b_hi)} for the names a
    variant keeps: r sampled in the region; a of them in the group (group_of); a_lo surely
    in it and a_hi possibly in it; b_lo surely not in it and b_hi possibly not
    (possible_groups). The region itself has no unknown end: `unknown` is a region."""
    cats = GROUPS[group]
    out = {}
    for cell, d in design.items():
        if not d["refused"]:
            continue
        kept = [r for r in d["members"] if variant == "all" or not r["leak"]]
        if not kept:
            sys.exit(f"stratum {cell} has no names left in variant {variant}")
        inr = [r for r in kept if region_of(r) == region]
        poss = [possible_groups(r, r.get("broadcaster", False)) for r in inr]
        out[cell] = (d["N"], len(kept), len(inr),
                     sum(group_of(r, r.get("broadcaster", False)) in cats for r in inr),
                     sum(p <= cats for p in poss), sum(bool(p & cats) for p in poss),
                     sum(not (p & cats) for p in poss), sum(not (p <= cats) for p in poss))
    return out


def region_makeup(design, variant):
    """{region: {"n": {stratum: sampled in region}, "share": (est, low, high),
    "groups": {group: (est, low, high)}}} over the refused names.

    share: the region's share of all refusals, post-stratified over the two refused strata;
    each stratum's total in the region gets exact bounds at 1 - 0.05/2 and the share's
    bounds are their sums (as group_shares).

    groups: the share of the region's refusals in each reporting group, A / (A + B) with A
    the refused names in region and group and B those in region and not in group, each a
    sum over the two refused strata. The four stratum totals (A and B in each stratum) get
    exact bounds at 1 - 0.05/4 each, so all four hold at once with 95% or more (Bonferroni
    over those four); A / (A + B) rises with each A and falls with each B, so its range
    over that box is A_lo / (A_lo + B_hi) to A_hi / (A_hi + B_lo): 95% or more for each row
    on its own. A_lo counts names surely in the group, A_hi those possibly in it; B_lo
    names surely not in it, B_hi those possibly not. NaN when the region has no sampled
    refused name (the estimate) or the bound's denominator is 0."""
    refused = [k for k in design if design[k]["refused"]]
    n_ref = sum(design[k]["N"] for k in refused)
    a_share, a_ratio = ALPHA / len(refused), ALPHA / (2 * len(refused))

    def ratio(a, b):
        return a / (a + b) if a + b else math.nan
    out = {}
    for reg in REGIONS:
        counts_by_group = {g: region_counts(design, reg, g, variant) for g in GROUPS}
        any_group = next(iter(counts_by_group.values()))      # N, n and r do not depend on the group
        est = lo = hi = 0.0
        for k in refused:
            N, n, r = any_group[k][:3]
            b = hyper_bounds(N, n, r, r, a_share)
            est, lo, hi = est + N * r / n, lo + b[0], hi + b[1]
        groups = {}
        for g, c in counts_by_group.items():
            A = B = A_lo = A_hi = B_lo = B_hi = 0.0
            for k in refused:
                N, n, r, a, a_lo, a_hi, b_lo, b_hi = c[k]
                A, B = A + N * a / n, B + N * (r - a) / n
                ba, bb = hyper_bounds(N, n, a_lo, a_hi, a_ratio), hyper_bounds(N, n, b_lo, b_hi, a_ratio)
                A_lo, A_hi, B_lo, B_hi = A_lo + ba[0], A_hi + ba[1], B_lo + bb[0], B_hi + bb[1]
            groups[g] = (ratio(A, B), ratio(A_lo, B_hi), ratio(A_hi, B_lo))
        out[reg] = {"n": {k: any_group[k][2] for k in refused}, "share": (est / n_ref, lo / n_ref, hi / n_ref),
                    "groups": groups}
    return out


# ---------------------------------------------------------------- output

def fmt(q, x):
    if q in RATES:
        return f"{100 * x:.2f}%" if x < 0.1 else f"{100 * x:.1f}%"
    if q == "rate_ratio":
        return f"{x:.1f}"
    return f"{round(x):,}"


def build(design, size):
    rows, results = [], {}
    for d, v in itertools.product(DEFINITIONS, VARIANTS):
        res, c = estimate(design, size, d, v)
        results[(d, v)] = (res, c)
        for q, _ in QUANTITIES:
            e, lo, hi = res[q]
            rows.append([d, v, q, f"{e:.6f}", f"{lo:.6f}", f"{hi:.6f}"])
    shares = {v: group_shares(design, v) for v in VARIANTS}
    for v in VARIANTS:                     # appended after the rows above, which stay as they were
        for g in GROUPS:
            e, lo, hi = shares[v][g]
            rows.append(["groups", v, f"share_refused_{g}", f"{e:.6f}", f"{lo:.6f}", f"{hi:.6f}"])
    regions = {v: region_makeup(design, v) for v in VARIANTS}
    for v in VARIANTS:                     # appended after the group rows, which stay as they were
        for reg in REGIONS:
            rows.append(["regions", v, f"share_refused_region_{reg}", *(f"{x:.6f}" for x in regions[v][reg]["share"])])
            for g in GROUPS:
                rows.append(["regions", v, f"region_{reg}_{g}", *(f"{x:.6f}" for x in regions[v][reg]["groups"][g])])
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CSV_COLS)
    w.writerows(rows)
    return buf.getvalue(), tables(design, size, results) + group_tables(design, shares) + region_tables(design, regions)


def pct(x):
    return "n/a" if math.isnan(x) else fmt("share_h_of_refused", x)


def region_tables(design, regions):
    """The audience-region section, appended after the reporting groups."""
    refused = [k for k in design if design[k]["refused"]]
    out = ["", "## Refusal make-up by audience region (news-correction.md, \"Audience regions\")", "",
           "Regions from the final audience class, countries and named region: US (narrow, exactly us), "
           "EU (narrow within the EU 27, or regional with only eu, benelux or baltic), other national or "
           "regional, broad, unknown. This is the make-up of refusals, not a refusal rate per region.", "",
           "Sampled refused names per region and stratum, and the region's share of all refusals; bounds "
           "from the two refused strata (1 - 0.05/2 each), 95% or more for each row on its own:", "",
           "| Region | " + " | ".join(f"n, {k}" for k in refused) + " | "
           + " | ".join(f"n, {k}, unflagged" for k in refused)
           + " | All names | Interval | Without flagged | Interval |",
           "|---|" + "---|" * (2 * len(refused) + 4)]
    for reg in REGIONS:
        a, nl = regions["all"][reg], regions["no_leak"][reg]
        out.append(f"| {REGION_LABELS[reg]} | " + " | ".join(str(a["n"][k]) for k in refused) + " | "
                   + " | ".join(str(nl["n"][k]) for k in refused)
                   + f" | {pct(a['share'][0])} | {pct(a['share'][1])} to {pct(a['share'][2])}"
                   f" | {pct(nl['share'][0])} | {pct(nl['share'][1])} to {pct(nl['share'][2])} |")
    for v, desc in VARIANTS.items():
        out += ["", f"Share of each region's refusals in each reporting group, {desc}. A / (A + B) over the "
                "two refused strata (A in region and group, B in region and not); the four stratum totals "
                "get exact bounds at 1 - 0.05/4 each, and the interval is the ratio's range over that box: "
                "95% or more for each cell on its own. A name whose missing answers leave its group open "
                "counts towards the group at the upper limit and away from it at the lower; n/a where the "
                "region has no sampled refused name:", "",
                "| Group | " + " | ".join(REGION_LABELS[r] for r in REGIONS) + " |",
                "|---|" + "---|" * len(REGIONS)]
        for g in GROUPS:
            cells = []
            for reg in REGIONS:
                e, lo, hi = regions[v][reg]["groups"][g]
                cells.append("n/a" if math.isnan(e) else f"{pct(e)} ({pct(lo)} to {pct(hi)})")
            out.append(f"| {GROUP_LABELS[g]} | " + " | ".join(cells) + " |")
    out.append("")
    return "\n".join(out)


def group_tables(design, shares):
    """The reporting-groups section, appended after the existing tables."""
    refused = [k for k in design if design[k]["refused"]]
    cells = refused + ["news"]
    mk = group_makeup(design, cells)
    n_ref = sum(design[k]["N"] for k in refused)
    out = ["", "## Reporting groups (labels.md, \"Reporting groups\")", "",
           "News publishers (by scope), broadcasters (TV and radio by the broadcaster tag, not "
           "publishers), magazines (editorial, not publishers) and other; first match wins in that "
           "order, and a name whose publisher answer is unknown is other.", "",
           "Sampled names per group (all names). The allowed, news-like stratum (`news`) shows what "
           "the news-like signal flags:", "",
           "| Group | " + " | ".join(cells) + " |", "|---|" + "---|" * len(cells)]
    for c in CATEGORIES:
        out.append(f"| {GROUP_LABELS[c]} | " + " | ".join(str(mk[c][k]) for k in cells) + " |")
    out.append("| total | " + " | ".join(str(len(design[k]["members"])) for k in cells) + " |")
    out.append("| publisher-broadcasters (among the publishers above) | "
               + " | ".join(str(mk["publisher_broadcaster"][k]) for k in cells) + " |")
    out += ["", f"Share of refusals in each group ({n_ref:,} refused names), post-stratified over the "
            "two refused strata; bounds from those two alone (1 - 0.05/2 each), 95% or more for each "
            "row on its own. A name whose missing answers leave its group open counts towards a "
            "group at the upper limit and away from it at the lower:", "",
            "| Group | All names | Interval | Without flagged | Interval |", "|---|---|---|---|---|"]
    for g in GROUPS:
        ea, la, ha = shares["all"][g]
        en, ln, hn = shares["no_leak"][g]
        out.append(f"| {GROUP_LABELS[g]} | {fmt('share_h_of_refused', ea)} | {fmt('share_h_of_refused', la)} to "
                   f"{fmt('share_h_of_refused', ha)} | {fmt('share_h_of_refused', en)} | "
                   f"{fmt('share_h_of_refused', ln)} to {fmt('share_h_of_refused', hn)} |")
    out.append("")
    return "\n".join(out)


def tables(design, size, results):
    sig = signal_contrast(design, size)
    out = ["# News vs other refusal contrast against the human labels: tables",
           "",
           "Generated by `python3 -I scripts/news_correction.py run`; do not edit. Method and reading: "
           "[news-correction.md](news-correction.md). Intervals: exact hypergeometric bounds per stratum at "
           f"level 1 - 0.05/{len(design)}, so that all hold together at 95% or more; conservative. "
           "Rows marked (*) read only the two refused strata and take their bounds from those "
           "two alone (1 - 0.05/2 each): 95% or more for that row on its own.",
           "",
           "## The news-like signal (no sample)",
           "",
           "| News-like names | Refused | Refusal rate, news-like | Refusal rate, other | News-like share of refusals |",
           "|---|---|---|---|---|",
           f"| {sig['news_like']:,} | {sig['refused_news_like']:,} of {sig['refused']:,} | "
           f"{100 * sig['rate_news_like']:.1f}% | {100 * sig['rate_other']:.2f}% | {100 * sig['share']:.1f}% |",
           ""]
    out += ["## What the news-like names that are not publishers are", "",
            "Site type of the sampled news-like names whose label is not `news_publisher = yes` "
            "(all names; publisher unknown included):", "",
            "| Site type | Refused, news-like | Allowed, news-like |", "|---|---|---|"]
    types = {}
    for cell in (REFUSED_S, "news"):
        for r in design[cell]["members"]:
            if r["news_publisher_final"] != "yes":
                types.setdefault(r["site_type_final"], {REFUSED_S: 0, "news": 0})[cell] += 1
    for t, c in sorted(types.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])):
        out.append(f"| {t} | {c[REFUSED_S]} | {c['news']} |")
    out += [f"| total, of {len(design[REFUSED_S]['members'])} and {len(design['news']['members'])} sampled | "
            f"{sum(c[REFUSED_S] for c in types.values())} | {sum(c['news'] for c in types.values())} |", ""]
    for d, desc in DEFINITIONS.items():
        out += [f"## H = {d} ({desc})", "",
                "Sampled names per stratum (N population, n labelled, H, unknown); all names / without flagged:", "",
                "| Stratum | N | n | H | unknown | n, unflagged | H, unflagged | unknown, unflagged |",
                "|---|---|---|---|---|---|---|---|"]
        ca, cn = results[(d, "all")][1], results[(d, "no_leak")][1]
        for cell in design:
            N, n, x, u = ca[cell]
            _, n2, x2, u2 = cn[cell]
            out.append(f"| {cell} | {N:,} | {n} | {x} | {u} | {n2} | {x2} | {u2} |")
        out += ["", "| Quantity | All names | Interval | Without flagged | Interval |", "|---|---|---|---|---|"]
        for q, label in QUANTITIES:
            ea, la, ha = results[(d, "all")][0][q]
            en, ln, hn = results[(d, "no_leak")][0][q]
            out.append(f"| {label} | {fmt(q, ea)} | {fmt(q, la)} to {fmt(q, ha)} | "
                       f"{fmt(q, en)} | {fmt(q, ln)} to {fmt(q, hn)} |")
        out.append("")
    return "\n".join(out)


def outputs(out_dir):
    return os.path.join(out_dir, "news-correction.csv"), os.path.join(out_dir, "news-correction-tables.md")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", default=OUT)
    sub.add_parser("check")
    sub.add_parser("broadcasters")
    a = p.parse_args(argv)

    def write(path, text):
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print(os.path.relpath(path, ROOT))

    def current(path, text):
        if not os.path.exists(path):
            return False
        with open(path, encoding="utf-8") as f:
            return f.read() == text
    tags_path = os.path.join(REF, BROADCASTERS)
    if a.cmd == "broadcasters":
        text = broadcasters_text()
        write(tags_path, text)
        rows = list(csv.DictReader(io.StringIO(text)))
        print(f"{len(rows)} names in scope, {sum(r['broadcaster'] == '1' for r in rows)} broadcasters, "
              f"{sum(r['unresolved'] == '1' for r in rows)} unresolved")
        return 0
    stale = []
    if a.cmd == "check" and not current(tags_path, broadcasters_text()):
        stale.append(tags_path)
    design, size = load()
    csv_text, md_text = build(design, size)
    if a.cmd == "run":
        for path, text in zip(outputs(a.out), (csv_text, md_text)):
            write(path, text)
        return 0
    stale += [path for path, text in zip(outputs(OUT), (csv_text, md_text)) if not current(path, text)]
    if stale:
        sys.exit("stale: " + ", ".join(os.path.relpath(s, ROOT) for s in stale)
                 + "; rerun `broadcasters` and `run`")
    print("news-correction outputs are current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
