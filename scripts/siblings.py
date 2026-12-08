"""The results this study takes from its two sibling repositories.

    python3 -I scripts/siblings.py [--near DIR]            copy them into study/siblings/
    python3 -I scripts/siblings.py [--near DIR] --check    recompute and compare, write nothing

agent-view-study and news-ai-access-study each hold a reproduce.py that computes its numbers from its
own data. This script runs it in the clones under --near (default: the folder that holds this
repository) and keeps what it prints, so that the paper's claims can be checked without the clones.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPOS = ("agent-view-study", "news-ai-access-study")


def results(clone):
    run = subprocess.run([sys.executable, "-I", str(clone / "reproduce.py")], capture_output=True, text=True)
    if run.returncode:
        raise SystemExit(f"{clone}: reproduce.py failed\n{run.stderr}")
    return run.stdout


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--near", type=Path, default=ROOT.parent)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    bad = 0
    for repo in REPOS:
        clone = a.near / repo
        if not (clone / "reproduce.py").is_file():
            raise SystemExit(f"no clone of {repo} under {a.near}")
        text, kept = results(clone), ROOT / "study" / "siblings" / f"{repo}.txt"
        if not a.check:
            kept.parent.mkdir(exist_ok=True)
            kept.write_text(text, encoding="utf-8")
        elif not kept.exists() or kept.read_text(encoding="utf-8") != text:
            print(f"DIFFERENT  {kept.relative_to(ROOT)}", file=sys.stderr)
            bad = 1
    return bad


if __name__ == "__main__":
    sys.exit(main())
