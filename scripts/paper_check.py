"""Checks for the paper folder.

    python3 -I scripts/paper_check.py [--ref origin/main] [--siblings ~/Projects]

On a branch whose new files are not on main yet, pass --ref HEAD.

1. Every row of paper/claims.csv has a known status and placement.
2. Every `source` and `output` path exists at --ref (default origin/main) in this
   repository, or, for `repo:path@commit doi:10....`, at that commit in the sibling
   clone under --siblings. Fp ids (CADI-...) and empty outputs are allowed only for
   rows whose status is pending or gap.
3. Every sibling reference carries the DOI of the archive set for that repository
   in ARCHIVES.

Exit 1 on any failure.
"""

import argparse
import csv
import os
import re
import subprocess
import sys
from pathlib import Path

STATUSES = {"finding", "nominal", "null", "not testable", "descriptive",
            "exploratory", "pending", "gap"}
PLACEMENTS = {"headline", "appendix", "news-ai-access", "cut"}
SIBLING = re.compile(r"^(?P<repo>[a-z0-9-]+):(?P<path>[^@]+)@(?P<commit>[0-9a-f]{7,40})"
                     r"(?: doi:(?P<doi>10\.\d{4,9}/\S+))?$")
# Sibling repository -> version DOI of its archive.
ARCHIVES = {"agent-view-study": "10.5281/zenodo.24904751",
            "news-ai-access-study": "10.5281/zenodo.24904755"}
FP_ID = re.compile(r"^CADI-[a-z]{8}$")


def status_words(status):
    """The status words before any qualifier in parentheses, split on 'and'."""
    return [w.strip() for w in re.split(r"\band\b", status.split("(")[0])]


def status_ok(status):
    """Every word is a known status; a qualifier in parentheses may follow."""
    words = status_words(status)
    return all(w in STATUSES for w in words)


def is_open(status):
    return bool({"pending", "gap"} & set(status_words(status)))


def git_has(repo_dir, ref, path):
    path = path.rstrip("/")
    r = subprocess.run(["git", "-C", str(repo_dir), "cat-file", "-e", f"{ref}:{path}"],
                       capture_output=True)
    return r.returncode == 0


def check_path(value, repo, ref, siblings):
    """Return None when the path resolves, else a reason. The DOI is left to check_doi."""
    m = SIBLING.match(value)
    if m:
        clone = siblings / m["repo"]
        if not clone.is_dir():
            return f"no clone of {m['repo']} under {siblings}"
        return None if git_has(clone, m["commit"], m["path"]) else "not at that commit"
    return None if git_has(repo, ref, value) else f"not at {ref}"


def check_doi(value, archives):
    """Return None for a local path or a sibling reference with its archive's DOI, else a reason."""
    m = SIBLING.match(value)
    if not m:
        return None
    want = archives.get(m["repo"])
    if want is None:
        return f"no archive DOI is set for {m['repo']}"
    if m["doi"] is None:
        return f"no DOI, expected doi:{want}"
    return None if m["doi"] == want else f"wrong DOI, expected doi:{want}"


def check_claims(claims_csv, repo, ref, siblings, archives=ARCHIVES):
    errors, notes = [], []
    with open(claims_csv, newline="") as fh:
        rows = list(csv.DictReader(fh))
    ids = [r["id"] for r in rows]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        errors.append(f"{dup}: duplicate id")
    for r in rows:
        rid = r["id"]
        if None in r or None in r.values():
            errors.append(f"{rid}: wrong number of columns (an unquoted comma?)")
            continue
        if not status_ok(r["status"]):
            errors.append(f"{rid}: unknown status {r['status']!r}")
        if r["placement"] not in PLACEMENTS:
            errors.append(f"{rid}: unknown placement {r['placement']!r}")
        open_row = is_open(r["status"])
        for field in ("source", "output"):
            value = r[field].strip()
            if not value:
                if field == "source" or not open_row:
                    errors.append(f"{rid}: empty {field}")
                continue
            if FP_ID.match(value):
                if not open_row:
                    errors.append(f"{rid}: {field} is an fp id but the row is not pending or gap")
                continue
            for reason in (check_path(value, repo, ref, siblings), check_doi(value, archives)):
                if reason:
                    errors.append(f"{rid}: {field} {value}: {reason}")
    return rows, errors, notes


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--siblings", default=str(Path.home() / "Projects"))
    ap.add_argument("--repo", default=os.getcwd())
    a = ap.parse_args(argv)
    repo, siblings = Path(a.repo), Path(a.siblings).expanduser()

    rows, errors, notes = check_claims(repo / "paper" / "claims.csv", repo, a.ref, siblings)

    print(f"claims: {len(rows)} rows")
    for n in notes:
        print(f"note  {n}")
    for e in errors:
        print(f"FAIL  {e}")
    print("OK" if not errors else f"{len(errors)} failure(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
