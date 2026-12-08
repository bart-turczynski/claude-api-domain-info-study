"""UT1 blacklist categories joined to the Tranco 100k domain_info answers
(study/ut1-categories.md). Offline: it reads stored files only and
asks nothing of any server.

Inputs (all read-only):
  - the UT1 archive `blacklists.tar.gz` (Universite Toulouse Capitole, Fabrice
    Prigent, https://dsi.ut-capitole.fr/blacklists/, CC BY-SA 4.0), stored under
    data/raw/ut1-<YYYYMMDD>/ and checked against data/raw/ut1-<YYYYMMDD>.sha256;
    it is read in place with tarfile, never unpacked;
  - the Public Suffix List copy data/raw/psl-<YYYYMMDD>/ (scripts/owner_families.py);
  - data/derived/domaininfo-names.csv, the stored answers (name, rank, can_fetch);
  - optionally (--reference) a names file such as study/reference/sample.csv, read
    for its `name` column only: those names are left out of every count, and only
    how many were left out is written. While the reference sample was labelled blind
    this was the default; since the final numbers pass the default is
    the full 100k.

Entry parsing ports news-ai-access R/status_network.R (status_lists_parse() and
status_network_host()): a line's
first field, or its second after an address; comment lines (# or !) and trailing
`#` comments dropped; `||host^`, `*.host` and `.host` lose their markers; lower
case, trailing dot dropped, non-ASCII through IDNA; a host must be dotted labels
of [a-z0-9_-] up to 63 characters, at most 253 in all, and not all digits and
dots (IPv4 addresses are counted apart).

Each valid host maps to its registrable domain under the PSL's ICANN section, the
rule the Tranco names already follow (inputs/tranco/README.md). For a Tranco name
and a category, the membership kind is `root` when some entry is the name itself
or `www.` plus the name, else `host_only` when entries name only deeper hosts.
`urls` entries (host/path) are kept apart: only the names they reach and no
domains entry reaches are counted (`url_only`). A name is `shared` when the PSL's
private section has a suffix at or below it (blogspot.com, amazonaws.com): its
hosts are often other people's tenants. `either` is root or host_only;
`either_not_press` drops the names UT1's own `press` category holds.

Two indirect standardisations give each row an expected refusal count from the
kept names' base rates: by rank band (`rank`), and by rank band crossed with the
probe's news-like signal (`rank_news`; Wikidata P31 news or media label, or a
Curlie News path on a root listing, as scripts/reference_sample.py rebuilds it
from data/derived/wikidata-facts.csv and data/derived/curlie-columns.csv).

Usage (stdlib only, run with python3 -I):
  python3 -I scripts/ut1_categories.py manifest --raw-dir data/raw/ut1-YYYYMMDD
      -> data/raw/ut1-YYYYMMDD.sha256
  python3 -I scripts/ut1_categories.py join --raw-dir ... [--psl-dir ...] [--names ...]
      [--tranco ...] [--reference ...] [--wikidata-facts ...] [--curlie ...] [--out-dir study]
      -> study/ut1-categories.csv (per category and kind: names, refused, rate and
         Wilson interval, expected refusals under each standardisation and the
         observed to expected ratio with an exact Poisson interval, reference names
         left out),
         study/ut1-categories-bands.csv (names and refused per rank band),
         study/ut1-categories-entries.csv (what each category file holds).
Committed outputs hold aggregate counts only, never a name's answer.
"""
import argparse, csv, math, os, re, sys, tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I leaves it off
import external_sources as es  # noqa: E402
import owner_families as of  # noqa: E402
import reference_sample as rs  # noqa: E402  (the probe's news-like patterns)
from external_sources import RunError  # noqa: E402

ROOT = es.ROOT
ARCHIVE = "blacklists.tar.gz"
RAW_DEFAULT = os.path.join(ROOT, "data/raw/ut1-20261204")
PSL_DEFAULT = os.path.join(ROOT, "data/raw/psl-20261113")
NAMES_DEFAULT = os.path.join(ROOT, "data/derived/domaininfo-names.csv")
TRANCO_DEFAULT = os.path.join(ROOT, "inputs/tranco/tranco_PY2NJ-top100k.csv")
REFERENCE_DEFAULT = ""  # the full 100k; pass study/reference/sample.csv for the blind runs
FACTS_DEFAULT = os.path.join(ROOT, "data/derived/wikidata-facts.csv")
CURLIE_DEFAULT = os.path.join(ROOT, "data/derived/curlie-columns.csv")
OUT_DEFAULT = os.path.join(ROOT, "study")
BANDS = (("1-1000", 1, 1000), ("1001-10000", 1001, 10000),
         ("10001-50000", 10001, 50000), ("50001-100000", 50001, 100000))
KINDS = ("root", "host_only", "either", "either_not_press")
PRESS = "press"
HOST_RE = re.compile(r"^[a-z0-9_-]{1,63}(\.[a-z0-9_-]{1,63})+$")
ADDR_RE = re.compile(r"^[0-9.]+$")
ALL = "(all names)"
Z = 1.959963984540054  # two-sided 95%


# ---- entries -------------------------------------------------------------------

def normalise_host(x):
    """status_network_host(): a host name or None. A non-ASCII label becomes its
    punycode (xn--) form, label by label, as scripts/owner_families.py ascii_rule()
    does for the PSL; no IDNA-2003 folding (straße stays distinct from strasse)."""
    h = x.strip().lower()
    if h.endswith("."):
        h = h[:-1]
    if not h:
        return None
    if not h.isascii():
        try:
            h = of.ascii_rule(h)
        except UnicodeError:
            return None
    if not HOST_RE.match(h) or ADDR_RE.match(h) or len(h) > 253:
        return None
    return h


def entry_field(line):
    """One list line -> its raw host field ('' for nothing): first field, or the
    second when the first is an address; '||' and '^...' and a leading '*.' or '.'
    removed."""
    f = line.split()
    if not f:
        return ""
    h = f[1] if (ADDR_RE.match(f[0]) or ":" in f[0]) and len(f) > 1 else f[0]
    if h.startswith("||"):
        h = h[2:]
    h = h.split("^", 1)[0]
    if h.startswith("*."):
        h = h[2:]
    elif h.startswith("."):
        h = h[1:]
    return h


def parse_entries(data, urls=False):
    """Bytes of a UT1 `domains` (or `urls`) file -> (hosts, stats). hosts: the set
    of valid hosts; stats counts lines, comments, bad (NUL or invalid UTF-8),
    address (IPv4) and invalid entries. A `urls` line is `host/path`: its host part
    is taken."""
    st = {"lines": 0, "comment": 0, "bad_bytes": 0, "address": 0, "invalid": 0, "valid": 0}
    hosts = set()
    for raw in data.split(b"\n"):
        raw = raw.rstrip(b"\r")
        if not raw.strip():
            continue
        st["lines"] += 1
        if b"\x00" in raw:
            st["bad_bytes"] += 1
            continue
        try:
            line = raw.decode("utf-8").strip()
        except UnicodeDecodeError:
            st["bad_bytes"] += 1
            continue
        if line.startswith(("#", "!")):
            st["comment"] += 1
            continue
        line = line.split("#", 1)[0].strip()
        if urls:
            line = re.sub(r"^[a-z]+://", "", line, flags=re.I).split("/", 1)[0].split(":", 1)[0]
        field = entry_field(line)
        if ADDR_RE.match(field.rstrip(".")):
            st["address"] += 1
            continue
        h = normalise_host(field)
        if h is None:
            st["invalid"] += 1
            continue
        st["valid"] += 1
        hosts.add(h)
    return hosts, st


# ---- Public Suffix List ----------------------------------------------------------

def parse_private(text):
    """PSL text -> the private-section rules, ASCII form, markers ('*.', '!') kept."""
    out, section = set(), False
    for line in text.splitlines():
        line = line.strip()
        if "===BEGIN PRIVATE DOMAINS===" in line:
            section = True
        elif "===END PRIVATE DOMAINS===" in line:
            section = False
        elif section and line and not line.startswith("//"):
            out.add(of.ascii_rule(line.split()[0].lower()))
    return out


def registrable(host, psl):
    """ICANN-section registrable domain of a host, '' when the host is a suffix."""
    labels = host.split(".")
    k = of.suffix_len(labels, psl)
    return "" if len(labels) <= k else ".".join(labels[-k - 1:])


def shared_roots(private, psl):
    """Registrable domains that hold a private-section suffix at or below them."""
    out = set()
    for rule in private:
        r = rule.lstrip("!")
        if r.startswith("*."):
            r = r[2:]
        root = registrable(r, psl)
        if root:
            out.add(root)
    return out


def load_psl_full(psl_dir):
    of.read_psl_run(psl_dir)
    with open(os.path.join(psl_dir, of.PSL_FILE), encoding="utf-8") as f:
        text = f.read()
    return of.parse_psl(text), parse_private(text)


# ---- membership -------------------------------------------------------------------

def memberships(hosts, names, psl):
    """Valid hosts of one category -> ({name: 'root'|'host_only'}, roots, no_root).
    roots: the distinct registrable domains of the hosts; no_root: hosts that are
    themselves public suffixes."""
    kind, roots, no_root = {}, set(), 0
    for h in hosts:
        r = registrable(h, psl)
        if not r:
            no_root += 1
            continue
        roots.add(r)
        if r in names:
            if h == r or h == "www." + r:
                kind[r] = "root"
            elif r not in kind:
                kind[r] = "host_only"
    return kind, roots, no_root


def url_names(hosts, names, psl):
    return {r for r in (registrable(h, psl) for h in hosts) if r in names}


# ---- statistics ------------------------------------------------------------------------

def wilson(k, n, z=Z):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def poisson_cdf(k, mu):
    """P(X <= k) for X ~ Poisson(mu)."""
    if mu == 0:
        return 1.0
    if k < 0:
        return 0.0
    lm = math.log(mu)
    logs = [i * lm - mu - math.lgamma(i + 1) for i in range(k + 1)]
    top = max(logs)
    return min(1.0, math.exp(top) * sum(math.exp(x - top) for x in logs))


def poisson_ci(k, alpha=0.05):
    """Exact (Garwood) interval for a Poisson mean given k events."""
    def solve(f, lo, hi):
        for _ in range(200):
            mid = (lo + hi) / 2
            if f(mid):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    top = max(10.0, 4.0 * (k + 10))
    lower = 0.0 if k == 0 else solve(lambda m: 1 - poisson_cdf(k - 1, m) < alpha / 2, 0.0, top)
    upper = solve(lambda m: poisson_cdf(k, m) > alpha / 2, 0.0, top)
    return (lower, upper)


def band_of(rank):
    for label, lo, hi in BANDS:
        if lo <= rank <= hi:
            return label
    raise RunError(f"rank {rank} is outside every band")


# ---- inputs --------------------------------------------------------------------------------

def check_raw(raw_dir, manifest_path):
    """The archive's sha256 against the committed manifest line for it."""
    rel = f"{os.path.basename(os.path.normpath(raw_dir))}/{ARCHIVE}"
    want = None
    with open(manifest_path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if len(parts) == 2 and parts[1] == rel:
                want = parts[0]
    if want is None:
        raise RunError(f"{manifest_path}: no line for {rel}")
    got = es.sha256(os.path.join(raw_dir, ARCHIVE))
    if got != want:
        raise RunError(f"{rel}: sha256 {got} is not the manifest's {want}")


def default_types(text):
    """global_usage -> {category: DEFAULT_TYPE}."""
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^NAME:\s*(\S+)", line)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r"^DEFAULT_TYPE:\s*(\S+)", line)
        if m and cur:
            out[cur] = m.group(1)
    return out


def read_archive(path):
    """The archive -> (categories, aliases, global_usage text). categories:
    {name: {'domains': bytes|None, 'urls': bytes|None, 'usage': str}}; aliases:
    {alias: target} from the symlinked directories."""
    cats, aliases, glob_usage = {}, {}, ""
    with tarfile.open(path, "r:gz") as t:
        for m in t:
            parts = m.name.split("/")
            if len(parts) == 2 and m.issym():
                aliases[parts[1]] = m.linkname
                continue
            if not m.isfile():
                continue
            if m.name == "blacklists/global_usage":
                glob_usage = t.extractfile(m).read().decode("utf-8", "replace")
                continue
            if len(parts) != 3 or parts[2] not in ("domains", "urls", "usage"):
                continue
            c = cats.setdefault(parts[1], {"domains": None, "urls": None, "usage": ""})
            data = t.extractfile(m).read()
            c[parts[2]] = data.decode("utf-8", "replace") if parts[2] == "usage" else data
    return cats, aliases, glob_usage


def read_answers(path):
    """domaininfo-names.csv -> {name: (rank, 'refused'|'allowed'|'no_answer')}.
    Anything but a stored true/false is no_answer, never allowed."""
    out = {}
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                v = row["can_fetch"]
                out[row["name"]] = (int(row["rank"]), "refused" if v == "false"
                                    else "allowed" if v == "true" else "no_answer")
    except (UnicodeDecodeError, KeyError, ValueError, csv.Error) as e:
        raise RunError(f"{path}: unreadable names file ({e!r})") from None
    return out


def read_news_like(facts_path, curlie_path):
    """The probe's model-free news-like signal, as scripts/reference_sample.py
    rebuilds it: a Wikidata P31 news or media label, or a Curlie News path on a root
    listing."""
    old = csv.field_size_limit(1 << 26)
    out = set()
    try:
        with open(facts_path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                labels = {s for part in (r["wd_p31_label"] or "").split(";")
                          for s in part.split("|") if s}
                if any(rs.NEWS.search(l) and not rs.NOT_NEWS.search(l) for l in labels):
                    out.add(r["domain"])
        with open(curlie_path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["cl_match_kind"] == "root" and any(
                        rs.CNEWS & set(p.split("/")) for p in (r["cl_cats"] or "").split(";")):
                    out.add(r["domain"])
    except (OSError, KeyError, csv.Error, UnicodeDecodeError) as e:
        raise RunError(f"news-like signal: unreadable input ({e!r})") from None
    finally:
        csv.field_size_limit(old)
    return out


def read_reference(path):
    """Names to leave out, from a `name` column; none without a path."""
    if not path:
        return set()
    with open(path, newline="", encoding="utf-8") as f:
        return {row["name"] for row in csv.DictReader(f)}


# ---- tables ------------------------------------------------------------------------------------

def base_rates(answers, kept, key):
    """Refusal share per stratum key(name) over the kept names (answered ones only)
    -> ({stratum: rate}, {stratum: names}, {stratum: refused})."""
    n, k = {}, {}
    for name in kept:
        if answers[name][1] == "no_answer":
            continue
        s = key(name)
        n[s] = n.get(s, 0) + 1
        k[s] = k.get(s, 0) + (answers[name][1] == "refused")
    return {s: k[s] / n[s] for s in n}, n, k


def summarise(group, answers, shared, standards):
    """A set of kept names -> the counts and statistics of one table row.
    standards: [(column suffix, key, rates)], one indirect standardisation each:
    expected refusals = the sum over answered names of their stratum's base rate,
    and observed / expected with an exact Poisson interval for the observed count."""
    names = len(group)
    refused = sum(answers[x][1] == "refused" for x in group)
    no_answer = sum(answers[x][1] == "no_answer" for x in group)
    answered = names - no_answer
    lo, hi = wilson(refused, answered)
    plo, phi = poisson_ci(refused)

    def f(x, d=4):
        return "" if x != x else f"{x:.{d}f}"
    row = {"names": names, "shared_names": sum(x in shared for x in group),
           "refused": refused, "no_answer": no_answer,
           "rate": f(refused / answered) if answered else "",
           "wilson_lo": f(lo), "wilson_hi": f(hi)}
    for suffix, key, rates in standards:
        e = math.fsum(rates[key(x)] for x in group if answers[x][1] != "no_answer")
        row[f"expected_{suffix}"] = f(e, 2)
        row[f"ratio_{suffix}"] = f(refused / e, 3) if e else ""
        row[f"ratio_{suffix}_lo"] = f(plo / e, 3) if e else ""
        row[f"ratio_{suffix}_hi"] = f(phi / e, 3) if e else ""
    return row


STANDARDS = ("rank", "rank_news")
CAT_COLS = (["category", "default_type", "kind", "names", "shared_names", "news_like_names",
             "refused", "no_answer", "rate", "wilson_lo", "wilson_hi"]
            + [c for s in STANDARDS for c in (f"expected_{s}", f"ratio_{s}", f"ratio_{s}_lo",
                                               f"ratio_{s}_hi")]
            + ["reference_excluded"])
BAND_COLS = ["category", "kind", "band", "names", "refused"]
ENTRY_COLS = ["category", "default_type", "usage_note", "domain_lines", "hosts", "addresses",
              "invalid", "suffix_only", "roots", "names_root", "names_host_only", "url_lines",
              "url_hosts", "names_url_only", "names_url_only_reference_excluded"]


def join(cats, glob_usage, answers, tranco_names, reference, psl, private, news_like):
    """-> (category rows, band rows, entry rows, info). news_like: the names with the
    probe's news-like signal, the second standardisation's stratum."""
    if set(answers) != tranco_names:
        raise RunError("the answers file's names are not the Tranco list's names")
    kept = tranco_names - reference
    shared = shared_roots(private, psl)

    def k_rank(x):
        return band_of(answers[x][0])

    def k_news(x):
        return (band_of(answers[x][0]), x in news_like)
    r_rank, bn, bk = base_rates(answers, kept, k_rank)
    r_news, _, _ = base_rates(answers, kept, k_news)
    standards = [("rank", k_rank, r_rank), ("rank_news", k_news, r_news)]
    types = default_types(glob_usage)
    cat_rows, band_rows, entry_rows = [], [], []

    def emit(cat, dtype, groups, excluded, kinds=KINDS):
        for kind in kinds:
            g = groups[kind]
            row = {"category": cat, "default_type": dtype, "kind": kind,
                   "news_like_names": len(g & news_like), "reference_excluded": excluded[kind]}
            row.update(summarise(g, answers, shared, standards))
            cat_rows.append(row)
            for label, _, _ in BANDS:
                gb = [x for x in g if band_of(answers[x][0]) == label]
                band_rows.append({"category": cat, "kind": kind, "band": label, "names": len(gb),
                                  "refused": sum(answers[x][1] == "refused" for x in gb)})

    found = {}
    for cat in sorted(cats):
        c = cats[cat]
        if c["domains"] is None:
            continue
        hosts, st = parse_entries(c["domains"])
        kinds, roots, no_root = memberships(hosts, tranco_names, psl)
        groups = {"root": {x for x, k in kinds.items() if k == "root"},
                  "host_only": {x for x, k in kinds.items() if k == "host_only"}}
        groups["either"] = groups["root"] | groups["host_only"]
        found[cat] = (c, hosts, st, kinds, roots, no_root, groups)
    press = found[PRESS][6]["either"] if PRESS in found else set()

    ref_in = reference & tranco_names
    emit(ALL, "", {"either": set(kept), "news_like": kept & news_like,
                   "not_news_like": kept - news_like},
         {"either": len(ref_in), "news_like": len(ref_in & news_like),
          "not_news_like": len(ref_in - news_like)},
         kinds=("either", "news_like", "not_news_like"))
    for cat, (c, hosts, st, kinds, roots, no_root, groups) in found.items():
        if cat != PRESS:
            groups["either_not_press"] = groups["either"] - press
        excluded = {k: len(g & reference) for k, g in groups.items()}
        groups = {k: g - reference for k, g in groups.items()}
        usage_lines = [l.strip() for l in c["usage"].splitlines() if l.strip()]
        dtype = types.get(cat) or next((l for l in usage_lines if not l.startswith("#")), "")
        note = " ".join(l.lstrip("#").strip() for l in usage_lines if l.startswith("#"))
        emit(cat, dtype, groups, excluded, kinds=[k for k in KINDS if k in groups])
        u_lines = u_hosts = 0
        u_only = u_excl = 0
        if c["urls"] is not None:
            uh, ust = parse_entries(c["urls"], urls=True)
            u_lines, u_hosts = ust["lines"], len(uh)
            reach = url_names(uh, tranco_names, psl) - set(kinds)
            u_excl = len(reach & reference)
            u_only = len(reach - reference)
        entry_rows.append({"category": cat, "default_type": dtype, "usage_note": note,
                           "domain_lines": st["lines"], "hosts": len(hosts),
                           "addresses": st["address"], "invalid": st["invalid"] + st["bad_bytes"],
                           "suffix_only": no_root, "roots": len(roots),
                           "names_root": len(groups["root"]),
                           "names_host_only": len(groups["host_only"]),
                           "url_lines": u_lines, "url_hosts": u_hosts, "names_url_only": u_only,
                           "names_url_only_reference_excluded": u_excl})
    info = {"kept": len(kept), "reference": len(reference & tranco_names), "band_names": bn,
            "band_refused": bk, "shared": len(shared & kept),
            "news_like": len(news_like & kept)}
    return cat_rows, band_rows, entry_rows, info


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def manifest(raw_dir, out=None):
    """data/raw/<run>.sha256: every file of the run, sorted, `sha256  <run>/<file>`."""
    run = os.path.basename(os.path.normpath(raw_dir))
    out = out or os.path.join(ROOT, "data/raw", run + ".sha256")
    files = sorted(f for f in os.listdir(raw_dir) if os.path.isfile(os.path.join(raw_dir, f)))
    with open(out, "w", encoding="utf-8") as f:
        for name in files:
            f.write(f"{es.sha256(os.path.join(raw_dir, name))}  {run}/{name}\n")
    return out


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("manifest")
    m.add_argument("--raw-dir", default=RAW_DEFAULT)
    m.add_argument("--out")
    j = sub.add_parser("join")
    j.add_argument("--raw-dir", default=RAW_DEFAULT)
    j.add_argument("--manifest")
    j.add_argument("--psl-dir", default=PSL_DEFAULT)
    j.add_argument("--names", default=NAMES_DEFAULT)
    j.add_argument("--tranco", default=TRANCO_DEFAULT)
    j.add_argument("--reference", default=REFERENCE_DEFAULT)
    j.add_argument("--wikidata-facts", default=FACTS_DEFAULT)
    j.add_argument("--curlie", default=CURLIE_DEFAULT)
    j.add_argument("--out-dir", default=OUT_DEFAULT)
    a = p.parse_args(argv)
    if a.cmd == "manifest":
        print(manifest(a.raw_dir, a.out))
        return 0
    man = a.manifest or os.path.join(
        ROOT, "data/raw", os.path.basename(os.path.normpath(a.raw_dir)) + ".sha256")
    try:
        check_raw(a.raw_dir, man)
        psl, private = load_psl_full(a.psl_dir)
        tranco = es.load_tranco(a.tranco)
        answers = read_answers(a.names)
        for rank, name in tranco:
            if answers.get(name, (None,))[0] != rank:
                raise RunError(f"{a.names}: ranks differ from the Tranco list")
        reference = read_reference(a.reference)
        news_like = read_news_like(a.wikidata_facts, a.curlie)
        cats, _, glob_usage = read_archive(os.path.join(a.raw_dir, ARCHIVE))
        cat_rows, band_rows, entry_rows, info = join(
            cats, glob_usage, answers, {n for _, n in tranco}, reference, psl, private, news_like)
    except RunError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    write_csv(os.path.join(a.out_dir, "ut1-categories.csv"), CAT_COLS, cat_rows)
    write_csv(os.path.join(a.out_dir, "ut1-categories-bands.csv"), BAND_COLS, band_rows)
    write_csv(os.path.join(a.out_dir, "ut1-categories-entries.csv"), ENTRY_COLS, entry_rows)
    print(f"categories {len(entry_rows)}; names kept {info['kept']}, reference names left out "
          f"{info['reference']}; shared-platform names {info['shared']}; news-like names "
          f"{info['news_like']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
