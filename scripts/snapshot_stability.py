"""Compare can_fetch on hosts shared between stored domain_info runs
(study/snapshot-stability.md, paper claim A08).

Reads four stored runs of the domain_info endpoint (this study's Tranco run and
three runs of sibling projects), keys each answer by the host as sent under the
matching rule of study/snapshot-stability.md, and counts, for each pair of runs,
the shared hosts, the agreements and the flips with their direction. No network:
it only reads stored files, each verified against a pinned sha256 first.

Blindness: a flipped host that is a reference-sample name (study/reference/
sample.csv and study/reference/labelling-*.csv) is counted, never named.

Usage (stdlib only):
  python3 -I scripts/snapshot_stability.py <out_dir> [--data <clone holding data/>]
      [--agent-view-study <path>] [--news-ai-access-study <path>]
      -> <out_dir>/snapshot-stability.md, <out_dir>/snapshot-stability.csv
The committed copies live in study/ (out_dir = study). Inputs are named relative to
their project (`news-ai-access-study:data/raw/...`), so the output does not depend on where
the clones sit. This study's own data/ is read from --data (default: this checkout;
data/ is not tracked, so pass the main clone when running from a worktree). The
sibling projects default to folders of that name next to the --data clone.
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Project roots, resolved at run time (see main): every input path below is
# "<project>:<path inside it>".
AV = "agent-view-study:data"
NEWS = "news-ai-access-study:"
CADI = "cadi:"
PROJECT_NAME = {"cadi": "claude-api-domain-info"}

# Pinned inputs, in the order the runs were asked. `answers` is the file the
# answers come from; `files` are every pinned file of the run (path, sha256);
# `manifest` is a committed hash manifest that must list the same hashes.
RUNS = [
    {
        "id": "agentview-2026-10-31",
        "project": "agent-view-study",
        "what": "Tranco top 3,000 of 2026-10-31 plus about 850 other probes",
        "endpoint": "https://claude.ai/api/web/domain_info",
        "kind": "jsonl",
        "dates": "2026-10-31",  # no per-row time
        "answers": AV + "/domain_info.jsonl",
        "list": AV + "/tranco-top3000.csv",
        "files": [
            (AV + "/domain_info.jsonl",
             "6a785b7d3af4f6643a87e239c44c7e9ec65d728046e035d1ea5b9a33c95e19dc"),
            (AV + "/tranco-top3000.csv",
             "a1a013401008cff1a6e04a40c048752ae0fcf9215f6385a01025eb16a1336f1a"),
        ],
        "manifest": None,
        "note": "No per-row time: the repository gives the date. Its answers leave out 150 phishing "
                "hostnames whose source does not allow sharing them.",
    },
    {
        "id": "domaininfo-2026-11-10",
        "project": "news-ai-access-study",
        "what": "news publisher hosts and roots",
        "endpoint": "https://api.anthropic.com/api/web/domain_info",
        "kind": "tsv",
        "answers": NEWS + "data/raw/domaininfo-2026-11-10/answers.tsv",
        "files": [
            (NEWS + "data/raw/domaininfo-2026-11-10/answers.tsv",
             "fd28ba9089b6346ab82db79e3acf345d5e6168e08e325109322a4e861c57bbe1"),
            (NEWS + "data/raw/domaininfo-2026-11-10/names.tsv",
             "c7bda17a4790205683e4c2ebc4f246bdc33885fcb16aa369ece4d546ab5d9b25"),
            (NEWS + "data/raw/domaininfo-2026-11-10/run.dcf",
             "675e8a8b489ae14f34812dcf758fccfbb76ae746d4c74ae68fd2b1a634d09e3d"),
        ],
        "manifest": NEWS + "data/raw/domaininfo-2026-11-10.sha256",
    },
    {
        "id": "domaininfo-tranco-PY2NJ",
        "project": "claude-api-domain-info (this study)",
        "what": "Tranco PY2NJ top 100,000",
        "endpoint": "https://api.anthropic.com/api/web/domain_info",
        "kind": "tsv",
        "answers": CADI + "data/raw/domaininfo-tranco-PY2NJ/answers.tsv",
        "files": [
            (CADI + "data/raw/domaininfo-tranco-PY2NJ/answers.tsv",
             "d0c09a1a5e2571900b74b2f82800bc65410d901e2b43c55f330d7d9ae9862d7f"),
            (CADI + "data/raw/domaininfo-tranco-PY2NJ/names.tsv",
             "c0d016f189f0aa8fe65401f0797370c833398028600f7007fc3fd873797943a5"),
            (CADI + "data/raw/domaininfo-tranco-PY2NJ/run.dcf",
             "8fb3d13fe185998796b5970b965e4d8f710c0e17e603a2eb1f4340ea5b3423ad"),
            (CADI + "data/derived/domaininfo-names.csv",
             "da0a24ad5739af7da5b0b2e49efafba148410ebabacc5ebb32732d7b25924512"),
        ],
        # The raw run has no committed manifest; the per-name table has one.
        "manifest": CADI + "data/derived/domaininfo.sha256",
        "note": "The raw run has no committed hash manifest (`data/raw/` holds none for it); "
                "its three files are pinned here, `names.tsv` matching `names_sha256` in "
                "`run.dcf`. The per-name table must carry the same answer for every host as "
                "the raw run, or the script stops.",
        "derived": CADI + "data/derived/domaininfo-names.csv",
    },
    {
        "id": "domaininfo-steinacker-2026-11-25",
        "project": "news-ai-access-study",
        "what": "Steinacker/Olsztyn news hosts and roots",
        "endpoint": "https://api.anthropic.com/api/web/domain_info",
        "kind": "tsv",
        "answers": NEWS + "data/raw/domaininfo-steinacker-2026-11-25/answers.tsv",
        "files": [
            (NEWS + "data/raw/domaininfo-steinacker-2026-11-25/answers.tsv",
             "cffba1a49c2ef116f7427dcd4b43340ba9af116f6f12a92a6e09f0a17848b9ed"),
            (NEWS + "data/raw/domaininfo-steinacker-2026-11-25/names.tsv",
             "ce47a165eb174cb51c6df91113b03c3edcd091c5c450ea24d2d2d6c2f53c1e9c"),
            (NEWS + "data/raw/domaininfo-steinacker-2026-11-25/run.dcf",
             "17731a354f5306241dd7cfd022de694b4adf18197c541281e9f02207ab6e83ea"),
        ],
        "manifest": NEWS + "data/raw/domaininfo-steinacker-2026-11-25.sha256",
    },
]

# The frozen 400-name sample, pinned. The labelling files are edited while
# labelling goes on; they are read too (rule 7) but must hold only sample names,
# so the withheld set, and this note, do not change as labels are added.
SAMPLE = ("study/reference/sample.csv",
          "9fd035774b8716799afae8e6e88c962a3b14b4637c4117a8d00055f1a57feb21")
LABELLING = "study/reference/labelling-*.csv"
TABLE_COLS = ["run_a", "dates_a", "run_b", "dates_b", "shared", "agree", "agree_true",
              "agree_false", "flips_true_to_false", "flips_false_to_true",
              "flips_withheld"]


# The note's opening and the matching rule, committed before any comparison ran.
HEAD = """\
# Snapshot comparison: `can_fetch` on names shared between stored runs

Paper claim A08. Every endpoint result in the paper comes from one snapshot
(`domaininfo-tranco-PY2NJ`, 2026-11-12/13). Sibling projects stored answers of the same
`domain_info` endpoint on other dates. This note compares `can_fetch` on the names those runs
share. It is a comparison, not a stability claim, and it says nothing about why an answer
differs. No new calls were made.

Written by `python3 -I scripts/snapshot_stability.py study`; do not edit by hand.

## Matching rule

Fixed before any comparison was run.

1. **Host as sent.** Each answer is keyed by the host string the run sent (`name` in an
   `answers.tsv`, `q` in a `domain_info.jsonl`), not by the domain the endpoint echoed.
2. **Case and trailing dot.** The key is that string lower-cased, with surrounding white space
   and one trailing dot removed. `Example.COM.` and `example.com` are one host.
3. **`www.` is kept.** `www.example.com` and `example.com` are two different hosts and are never
   matched to each other. No other rewriting: no scheme, port or path stripping, no
   registrable-domain folding. A string that is not a bare host simply matches nothing.
4. **Errors.** Only an answer counts: HTTP 200 and a `can_fetch` that is true or false (and, in
   an `answers.tsv`, a row marked `final`). A failed attempt, a 429, a non-200 or a body without a
   boolean `can_fetch` is ignored. A host with no answer is not in the run.
5. **Repeated asks.** A host asked more than once in one run (several rows, or several strings
   that fold to one key under rule 2) takes its final successful answer: the last answering row
   in file order. Every stored run appends in the order it asked, so file order is time order.
6. **Pairs.** Runs are compared pairwise, the earlier run as A. A shared host is one with an
   answer in both runs. It agrees when both answers are equal; it flips true→false when A said
   true and B false, and false→true the other way round.
7. **Blindness.** A 400-name reference sample is being labelled blind to `can_fetch`. Flipped
   hosts are counted in the table. A flipped host is listed by name only if it is not a
   reference-sample name (the `name` column of `study/reference/sample.csv` and of
   `study/reference/labelling-*.csv`, keyed as in rule 2); the rest are counted as withheld.
"""


class RunError(Exception):
    pass


# ---- matching rule -----------------------------------------------------------

def host_key(sent):
    """Rule 2 and 3: lower-case, trim, drop one trailing dot; keep www."""
    h = sent.strip().lower()
    if h.endswith("."):
        h = h[:-1]
    return h


def keyed(asks):
    """Rules 4 and 5. asks: (host as sent, can_fetch or None, time or '') in
    file order; None marks an attempt that is not an answer. Returns
    {key: (can_fetch, time)} with the last answer per key, and the number of
    keys that had more than one answer."""
    out, seen = {}, {}
    for sent, cf, t in asks:
        if cf is None:
            continue
        k = host_key(sent)
        seen[k] = seen.get(k, 0) + 1
        out[k] = (cf, t)
    return out, sum(1 for n in seen.values() if n > 1)


def parse_tsv(lines):
    """answers.tsv rows -> asks. An answer is final TRUE, HTTP 200 and
    can_fetch TRUE or FALSE."""
    rows = csv.DictReader(lines, delimiter="\t", quoting=csv.QUOTE_NONE)
    need = {"time", "name", "final", "http_status", "can_fetch"}
    if not need <= set(rows.fieldnames or ()):
        raise RunError("answers.tsv lacks columns %s" % sorted(need - set(rows.fieldnames or ())))
    asks = []
    for r in rows:
        cf = {"TRUE": True, "FALSE": False}.get(r["can_fetch"])
        ok = r["final"] == "TRUE" and r["http_status"] == "200" and cf is not None
        asks.append((r["name"], cf if ok else None, r["time"]))
    return asks


def parse_jsonl(lines):
    """domain_info.jsonl rows ({q, code, can_fetch, ...}) -> asks, no time."""
    asks = []
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            raise RunError("line %d is not JSON" % i)
        if not isinstance(r, dict):
            raise RunError("line %d is not a JSON object" % i)
        cf, q = r.get("can_fetch"), r.get("q")
        ok = r.get("code") == 200 and isinstance(cf, bool) and isinstance(q, str) and q.strip()
        asks.append((q if isinstance(q, str) else "", cf if ok else None, ""))
    return asks


def near_sample(key, sample):
    """Rule 7, read cautiously: a host is withheld when it is a sample name, or
    a `www.` form, subdomain or parent domain of one, so a listed flip gives no
    hint about any sample name."""
    def bare(h):
        return h[4:] if h.startswith("www.") else h
    k = bare(key)
    for s in sample:
        s = bare(s)
        if k == s or k.endswith("." + s) or s.endswith("." + k):
            return True
    return False


def compare(a, b, sample):
    """Rule 6 and 7 for one pair of keyed runs (A earlier). Returns the
    counts and the flips [(key, cf_a, time_a, cf_b, time_b)] of non-sample
    hosts, sorted by key."""
    shared = sorted(set(a) & set(b))
    c = dict(shared=len(shared), agree=0, agree_true=0, agree_false=0,
             flips_true_to_false=0, flips_false_to_true=0, flips_withheld=0)
    listed = []
    for k in shared:
        (x, tx), (y, ty) = a[k], b[k]
        if x == y:
            c["agree"] += 1
            c["agree_true" if x else "agree_false"] += 1
            continue
        c["flips_true_to_false" if x else "flips_false_to_true"] += 1
        if near_sample(k, sample):
            c["flips_withheld"] += 1
        else:
            listed.append((k, x, tx, y, ty))
    return c, listed


# ---- inputs ------------------------------------------------------------------

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify(run):
    for path, want in run["files"]:
        if not os.path.isfile(path):
            raise RunError("missing input %s" % path)
        got = sha256(path)
        if got != want:
            raise RunError("sha256 mismatch for %s: pinned %s, found %s" % (path, want, got))
    if run.get("manifest"):
        listed = read_manifest(run["manifest"])
        matched = 0
        for path, want in run["files"]:
            for rel, h in listed.items():
                if path.endswith("/" + rel):
                    if h != want:
                        raise RunError("%s lists %s for %s, pinned %s"
                                       % (run["manifest"], h, rel, want))
                    matched += 1
        if not matched:
            raise RunError("%s lists none of the pinned files" % run["manifest"])


def read_manifest(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            if len(parts) != 2 or not re.fullmatch(r"[0-9a-f]{64}", parts[0]):
                raise RunError("%s: malformed line %r" % (path, line))
            out[parts[1].lstrip("*")] = parts[0]
    return out


def load_run(run):
    with open(run["answers"], encoding="utf-8", newline="") as f:
        asks = (parse_jsonl if run["kind"] == "jsonl" else parse_tsv)(f)
    answers, repeated = keyed(asks)
    times = sorted(t for _, t in answers.values() if t)
    dates = run.get("dates") or _date_span(times)
    info = dict(asks=len(asks), errors=sum(1 for a in asks if a[1] is None),
                hosts=len(answers), repeated=repeated,
                true=sum(1 for cf, _ in answers.values() if cf),
                false=sum(1 for cf, _ in answers.values() if not cf), dates=dates)
    if run.get("list"):
        with open(run["list"], encoding="utf-8", newline="") as f:
            listed = {host_key(r[1]) for r in csv.reader(f) if len(r) > 1}
        info["from_list"] = sum(1 for k in answers if k in listed)
    if run.get("derived"):
        check_derived(run["derived"], answers)
    return answers, info


def _date_span(times):
    if not times:
        return ""
    lo, hi = times[0][:10], times[-1][:10]
    if lo == hi:
        return lo
    return lo + "/" + (hi[8:10] if lo[:8] == hi[:8] else hi)


def check_derived(path, answers):
    """The committed per-name table must carry the same answers as the raw run."""
    with open(path, encoding="utf-8", newline="") as f:
        table = {host_key(r["name"]): r["can_fetch"] for r in csv.DictReader(f)
                 if r["can_fetch"] in ("true", "false")}
    raw = {k: "true" if cf else "false" for k, (cf, _) in answers.items()}
    if table != raw:
        raise RunError("%s disagrees with the raw answers (%d vs %d hosts)"
                       % (path, len(table), len(raw)))


def load_sample(repo, pinned=None):
    """Sample names (keyed as in rule 2) from the pinned sample file, after
    checking that every labelling file holds only those names. Returns the names
    and the sample file's (path, sha256)."""
    rel, want = pinned or SAMPLE
    path = os.path.join(repo, rel)
    if not os.path.isfile(path):
        raise RunError("missing reference sample %s" % path)
    got = sha256(path)
    if got != want:
        raise RunError("sha256 mismatch for %s: pinned %s, found %s" % (rel, want, got))
    names = read_names(path)
    for lab in sorted(glob.glob(os.path.join(repo, LABELLING))):
        extra = read_names(lab) - names
        if extra:
            raise RunError("%s holds %d names that are not in %s"
                           % (os.path.relpath(lab, repo), len(extra), rel))
    return names, [(rel, want)]


def read_names(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f)
        if "name" not in (rows.fieldnames or ()):
            raise RunError("%s has no name column" % path)
        return {host_key(r["name"]) for r in rows if r["name"].strip()}


def resolve(spec, roots):
    """A copy of a run spec with "<project>:<path>" names turned into paths
    under roots, and the project-relative names kept for the note."""
    def path(name):
        proj, rel = name.split(":", 1)
        return os.path.join(roots[proj], rel)
    out = dict(spec)
    out["shown"] = [(show(n), h) for n, h in spec["files"]]
    out["files"] = [(path(n), h) for n, h in spec["files"]]
    for key in ("answers", "list", "derived", "manifest"):
        if spec.get(key):
            out[key] = path(spec[key])
            if key == "manifest":
                out["manifest_shown"] = show(spec[key])
    return out


def show(name):
    proj, rel = name.split(":", 1)
    return "%s:%s" % (PROJECT_NAME.get(proj, proj), rel)


def check_order(runs):
    """Rule 6 needs RUNS in the order the runs were asked."""
    starts = [i["dates"][:10] for _, _, i in runs]
    if starts != sorted(starts):
        raise RunError("RUNS is not in date order: %s" % ", ".join(starts))


# ---- output ------------------------------------------------------------------

def build(runs, sample):
    """runs: [(spec, answers, info)] in date order. Returns table rows and
    the listed flips [(run_a, run_b, flip)]."""
    rows, flips = [], []
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            (ra, a, ia), (rb, b, ib) = runs[i], runs[j]
            c, listed = compare(a, b, sample)
            rows.append(dict(run_a=ra["id"], dates_a=ia["dates"], run_b=rb["id"],
                             dates_b=ib["dates"], **c))
            flips.extend((ra, ia, rb, ib, f) for f in listed)
    return rows, flips


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, TABLE_COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def tf(x):
    return "true" if x else "false"


def render_md(runs, rows, flips, sample_files):
    out = [HEAD.rstrip("\n"), "", "## Inputs", "",
           "Each file is checked against the sha256 below before it is read; a mismatch stops "
           "the script. Paths are given as `project:path inside it`. Read-only, no network.", ""]
    for spec, _, info in runs:
        out.append("**`%s`** (%s): %s; endpoint `%s`; asked %s."
                   % (spec["id"], spec["project"], spec["what"], spec["endpoint"], info["dates"]))
        out.append("")
        for path, h in spec["shown"]:
            out.append("- `%s`  \n  `%s`" % (path, h))
        if spec.get("manifest"):
            out.append("- matched against the committed manifest `%s`" % spec["manifest_shown"])
        if spec.get("note"):
            out += ["", spec["note"]]
        out.append("")
    out += ["Reference sample (rule 7), read from this repository and pinned; every "
            "`study/reference/labelling-*.csv` must hold only its names. A flip is withheld "
            "when its host is a sample name or a `www.` form, subdomain or parent of one.", ""]
    out += ["- `%s`  \n  `%s`" % p for p in sample_files]
    out += ["", "## Runs", "",
            "| run | dates | asks | not an answer | hosts answered | of them repeated | "
            "true | false |", "|---|---|--:|--:|--:|--:|--:|--:|"]
    for spec, _, i in runs:
        out.append("| `%s` | %s | %d | %d | %d | %d | %d | %d |"
                   % (spec["id"], i["dates"], i["asks"], i["errors"], i["hosts"],
                      i["repeated"], i["true"], i["false"]))
    for spec, _, i in runs:
        if "from_list" in i:
            out += ["", "`%s`: %d of its %d hosts are on its Tranco top-3,000 list; the rest "
                    "are other probes, kept as sent (rule 3)." % (spec["id"], i["from_list"],
                                                                      i["hosts"])]
    out += ["", "## Pairwise table", "",
            "Also in `study/snapshot-stability.csv`. A is the earlier run. Flips true→false: "
            "A true, B false.", "",
            "| run A | dates A | run B | dates B | shared | agree | agree true | agree false | "
            "true→false | false→true | flips withheld |",
            "|---|---|---|---|--:|--:|--:|--:|--:|--:|--:|"]
    for r in rows:
        out.append("| `%s` | %s | `%s` | %s | %d | %d | %d | %d | %d | %d | %d |"
                   % (r["run_a"], r["dates_a"], r["run_b"], r["dates_b"], r["shared"],
                      r["agree"], r["agree_true"], r["agree_false"],
                      r["flips_true_to_false"], r["flips_false_to_true"], r["flips_withheld"]))
    withheld = sum(r["flips_withheld"] for r in rows)
    nflips = sum(r["flips_true_to_false"] + r["flips_false_to_true"] for r in rows)
    out += ["", "## Flipped hosts", "",
            "%d flips in all pairs; %d of them are reference-sample hosts and are withheld "
            "(counted above, not named). The others:" % (nflips, withheld), ""]
    if flips:
        out += ["| host | run A | A | date A | run B | B | date B |",
                "|---|---|---|---|---|---|---|"]
        for ra, ia, rb, ib, (k, x, tx, y, ty) in flips:
            out.append("| `%s` | `%s` | %s | %s | `%s` | %s | %s |"
                       % (k, ra["id"], tf(x), tx[:10] or ia["dates"], rb["id"], tf(y),
                          ty[:10] or ib["dates"]))
    else:
        out.append("None.")
    out += ["", "## Paragraph for the paper", "", paragraph(runs, rows, withheld), ""]
    return "\n".join(out)


def paragraph(runs, rows, withheld):
    main = "domaininfo-tranco-PY2NJ"
    parts = []
    for r in rows:
        if main not in (r["run_a"], r["run_b"]):
            continue
        other = r["run_b"] if r["run_a"] == main else r["run_a"]
        odate = r["dates_b"] if r["run_a"] == main else r["dates_a"]
        flips = r["flips_true_to_false"] + r["flips_false_to_true"]
        part = "%s hosts with the run of %s (`%s`), of which %s agree and %d %s" % (
            fmt(r["shared"]), odate, other, fmt(r["agree"]), flips,
            "differs" if flips == 1 else "differ")
        if flips:
            part += " (%d true→false, %d false→true, earlier run first)" % (
                r["flips_true_to_false"], r["flips_false_to_true"])
        parts.append(part)
    others = [(s, i) for s, _, i in runs if s["id"] != main]
    main_dates = [i["dates"] for s, _, i in runs if s["id"] == main][0]
    span = sorted(d for _, i in others for d in date_ends(i["dates"]))
    via = [s["id"] for s, _ in others if "api.anthropic.com" not in s["endpoint"]]
    note = (" (`%s` asked it through claude.ai)" % "`, `".join(via)) if via else ""
    blind = ("%d flipped reference-sample hosts are counted but not named" % withheld
             if withheld else "no flipped host is a reference-sample name")
    return ("All endpoint results in this paper come from one snapshot, asked on %s. "
            "Stored answers of the same `domain_info` endpoint from %d other runs%s, asked "
            "between %s and %s for other projects, share hosts with it. Matching each host as "
            "sent (case and a trailing dot folded, `www.` kept, last successful answer per "
            "host), the snapshot shares %s. This compares answers on shared hosts only and "
            "does not say why an answer differs; %s (study/snapshot-stability.md)."
            % (main_dates, len(others), note, span[0], span[-1], "; ".join(parts), blind))


def date_ends(d):
    """'2026-11-12/13' -> ['2026-11-12', '2026-11-13']; '2026-10-31' -> itself."""
    if "/" not in d:
        return [d]
    lo, hi = d.split("/", 1)
    return [lo, hi if len(hi) == 10 else lo[:8] + hi]


def fmt(n):
    return "{:,}".format(n)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out_dir")
    ap.add_argument("--repo", default=ROOT, help="repository root holding study/reference")
    ap.add_argument("--data", default=ROOT, help="clone of this study holding data/")
    ap.add_argument("--agent-view-study", help="default: agent-view-study next to --data")
    ap.add_argument("--news-ai-access-study", help="default: news-ai-access-study next to --data")
    args = ap.parse_args(argv)
    data = os.path.abspath(args.data)
    near = os.path.dirname(data)
    roots = {"cadi": data,
             "agent-view-study": args.agent_view_study or os.path.join(near, "agent-view-study"),
             "news-ai-access-study": args.news_ai_access_study or os.path.join(near, "news-ai-access-study")}
    try:
        specs = [resolve(spec, roots) for spec in RUNS]
        for spec in specs:
            verify(spec)
        sample, sample_files = load_sample(args.repo)
        runs = []
        for spec in specs:
            answers, info = load_run(spec)
            runs.append((spec, answers, info))
        check_order(runs)
        rows, flips = build(runs, sample)
        os.makedirs(args.out_dir, exist_ok=True)
        write_csv(os.path.join(args.out_dir, "snapshot-stability.csv"), rows)
        with open(os.path.join(args.out_dir, "snapshot-stability.md"), "w",
                  encoding="utf-8", newline="\n") as f:
            f.write(render_md(runs, rows, flips, sample_files))
    except (RunError, OSError, ValueError, KeyError, csv.Error) as e:
        print("snapshot_stability: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
