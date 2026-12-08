#!/usr/bin/env python3
"""Rebuild the paper's results from the stored data, then check them.

    python3 rebuild.py            every result, table and figure, and the paper
    python3 rebuild.py --quick    skip the slow bootstrap (fit_eu.R)
    python3 rebuild.py --no-paper stop before the PDF (no TeX needed)
    python3 rebuild.py --list     print the steps and run none
    python3 rebuild.py --record   run nothing; store the hashes of the results as they are now

Nothing is downloaded. Each step writes its results where the repository keeps them; at the end every
result must have the hash stored in study/results.sha256. Exit 0 if so, 1 if a result differs or is
missing, or a step failed.

Needs: the data archive unpacked here (README.md), clones of agent-view-study and
news-ai-access-study beside this one, Python 3.9 or later, and R with mgcv and jsonlite. The figures need
the TeX font Latin Modern; the paper needs pandoc, XeTeX and qpdf.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NEAR = ROOT.parent
HASHES = "study/results.sha256"
PY = [sys.executable, "-I", "-B"]
R = ["Rscript"]
LEDGER = "data/raw/commoncrawl-optout-20261202/ledger.csv"
PSL = "data/raw/psl-20261113"
CE, DC = "study/country-explain", "study/deal-comparison"


def steps(work):
    """(what, command, results it writes, where its output goes or None)"""
    w = str(work)
    return [
        ("endpoint answers per domain", R + ["run.R"],
         ["data/derived/domaininfo-names.csv", "data/derived/domaininfo-summary.csv",
          "data/derived/domaininfo.sha256"], None),
        ("news-like domains", PY + ["scripts/news_like.py", "sets", f"{w}/probe/news_sets.json"], [], None),
        ("news-like rates", PY + ["scripts/news_like.py", "rates"], ["study/news-like-rates.csv"], None),
        ("sibling results", PY + ["scripts/siblings.py"],
         ["study/siblings/agent-view-study.txt", "study/siblings/news-ai-access-study.txt"], None),
        ("comparison with other runs", PY + ["scripts/snapshot_stability.py", "study"],
         ["study/snapshot-stability.csv", "study/snapshot-stability.md"], None),
        ("news publishers by country",
         PY + ["study/probe-20261113/news_roots.py", str(NEAR / "news-ai-access-study"), f"{PSL}/public_suffix_list.dat"],
         [], "study/probe-20261113/news_roots.out"),
        ("owner families", PY + ["scripts/owner_families.py", "summary"], ["study/owner-families.csv"], None),
        ("model labels", PY + ["scripts/haiku_names.py", "counts"], ["study/haiku-counts.csv"], None),
        ("UT1 categories", PY + ["scripts/ut1_categories.py", "join", "--raw-dir", "data/raw/ut1-20261204", "--psl-dir", PSL],
         ["study/ut1-categories.csv", "study/ut1-categories-bands.csv", "study/ut1-categories-entries.csv"], None),
        ("USTR, book and lyrics sites", PY + ["scripts/copyright_services.py", "join"],
         ["study/copyright-services-counts.csv", "study/copyright-services-joined.csv"], None),
        ("human reference labels", PY + ["scripts/news_correction.py", "run"],
         ["study/news-correction.csv", "study/news-correction-tables.md"], None),
        ("figures of the methods", PY + ["scripts/method_facts.py"], ["study/method-facts.csv"], None),
        ("country model", R + ["scripts/country_pooling.R", str(ROOT), f"{w}/probe/news_sets.json", "study/country-pooling.csv"],
         ["study/country-pooling.csv"], None),
        ("countries per domain", R + [f"{CE}/pername.R", f"{w}/pername.csv"], [], None),
        ("EU, news-like and other", PY + [f"{CE}/eu_news.py", w], [], f"{CE}/eu_news.out"),
        ("EU outside news", PY + [f"{CE}/eu_prep.py", w, LEDGER], [], f"{CE}/eu_prep.out"),
        ("EU press-family test (slow)", R + [f"{CE}/fit_eu.R", w], [], f"{CE}/fit_eu.out"),
        ("opt-outs and the earlier deal ledger",
         PY + [f"{CE}/ledger_deals.py", w, LEDGER, f"{DC}/ledger-deals-d5e4a51.csv"], [], f"{CE}/ledger_deals.out"),
        ("whole owners resampled", PY + [f"{CE}/owner_clusters.py", str(ROOT), w], [], f"{CE}/owner_clusters.out"),
        ("deals", PY + ["scripts/deal_comparison.py", "run", "--data-dir", "data", "--full-100k", "--out", f"{DC}/full-100k"],
         [f"{DC}/full-100k/results.json", f"{DC}/full-100k/exposed-roots.csv", f"{DC}/full-100k/README.md"], None),
        ("deals by owner size", PY + [f"{DC}/by_owner_size.py", str(ROOT)], [], f"{DC}/by_owner_size.out"),
        ("lawsuits", PY + ["scripts/dispute_comparison.py", "run", "--data-dir", "data", "--reference", "",
                           "--out", "study/dispute-comparison/full-100k"],
         [f"study/dispute-comparison/full-100k/{f}" for f in ("results.json", "a-cases.csv", "exposed-roots.csv")], None),
        ("tables", PY + ["scripts/paper_tables.py"], [f"paper/tables/{t}.md" for t in ("rates", "countries", "overlap")], None),
        ("figures", R + ["scripts/paper_figures.R"],
         [f"paper/figures/{f}.svg" for f in ("fig1-countries", "fig2-eu", "fig3-categories", "fig4-popularity",
                                             "fig5-signs", "fig6-ties")], None),
        ("every number in the paper against its result", PY + ["scripts/claims_map.py"], [], "paper/claims-map-report.md"),
        ("paper", PY + ["scripts/paper_build.py"], [], None),
    ]


def digest(rel):
    p = ROOT / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def written(todo):
    return [r for _, _, files, out in todo for r in files + ([out] if out else [])]


def record():
    """Store the hash of every result as it is on disk."""
    now = {r: digest(r) for r in written(steps(Path("work")))}
    missing = [r for r in now if now[r] is None]
    if missing:
        sys.exit(f"missing: {missing}")
    (ROOT / HASHES).write_text("".join(f"{now[r]}  {r}\n" for r in sorted(now)), encoding="utf-8")
    print(f"{HASHES}: {len(now)} results")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--no-paper", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    if a.record:
        return record()
    env = dict(os.environ, LC_ALL="en_US.UTF-8")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        todo = [s for s in steps(work) if not (a.quick and "(slow)" in s[0]) and not (a.no_paper and s[0] == "paper")]
        if a.list:
            for what, cmd, _, _ in todo:
                print(f"{what}: {' '.join(cmd)}")
            return 0
        results = written(todo)
        stored = dict(reversed(line.split()) for line in (ROOT / HASHES).read_text(encoding="utf-8").splitlines())
        # Country covariates (population, income, cultural distance) are inputs here, not results.
        (work / "probe").mkdir()
        for name in ("countries.csv", "countries-cfst.csv"):
            shutil.copy(ROOT / CE / name, work / name)
        for i, (what, cmd, _, out) in enumerate(todo, 1):
            print(f"[{i}/{len(todo)}] {what}", end=" ", flush=True)
            start = time.time()
            run = subprocess.run(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if run.returncode:
                print("FAILED")
                sys.stderr.write(run.stdout.decode(errors="replace")[-3000:])
                sys.stderr.write(run.stderr.decode(errors="replace")[-3000:])
                return 1
            if out:
                (ROOT / out).write_bytes(run.stdout)
            print(f"{time.time() - start:.0f} s")
    changed = [r for r in results if digest(r) is None or digest(r) != stored.get(r)]
    for r in changed:
        print(f"{'CHANGED' if digest(r) else 'MISSING'}  {r}")
    print(f"{len(results) - len(changed)} of {len(results)} results are the same" + ("" if changed else ": OK"))
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
