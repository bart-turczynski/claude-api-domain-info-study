#!/usr/bin/env python3
"""Repeat the full-100k deal run with more decimals, to read figures that fall on a rounding tie.

usage: python3 unrounded.py <repo with data/> <empty folder for the run> > unrounded.out

Same script, inputs and seeds as study/deal-comparison/full-100k; only the rounding of the stored
figures changes. Every stored decimal must agree with the repeat. Takes about 4 minutes.
"""
import builtins
import contextlib
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
import deal_comparison  # noqa: E402
import dispute_comparison  # noqa: E402


def finer(x, places=None):
    return builtins.round(x) if places is None else builtins.round(x, places + 7)


def pairs(a, b, path=""):
    """Each stored value beside the repeat's; a missing or extra key stops the comparison."""
    if isinstance(a, dict):
        if a.keys() != b.keys():
            sys.exit(f"{path}: other keys")
        for k in a:
            yield from pairs(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list):
        if len(a) != len(b):
            sys.exit(f"{path}: other length")
        for i, (x, y) in enumerate(zip(a, b)):
            yield from pairs(x, y, f"{path}/{i}")
    else:
        yield path, a, b


def main(repo, out):
    deal_comparison.round = dispute_comparison.round = finer
    with contextlib.redirect_stdout(sys.stderr):
        deal_comparison.main(["run", "--data-dir", os.path.join(repo, "data"), "--out", out, "--full-100k"])
    with open(os.path.join(HERE, "full-100k", "results.json"), encoding="utf-8") as f:
        stored = json.load(f)
    with open(os.path.join(out, "results.json"), encoding="utf-8") as f:
        again = json.load(f)
    decimals = 0
    for path, a, b in pairs(stored, again):
        if isinstance(a, float):
            decimals += 1
            if abs(a - b) > 0.000501:
                sys.exit(f"{path}: stored {a}, repeat {b}")
        elif a != b:
            sys.exit(f"{path}: stored {a}, repeat {b}")
    print(f"stored decimals that agree with the repeat: {decimals} of {decimals}")
    for design in ("primary", "companion"):
        r = again[design]
        for key, label in (("site", "per site"), ("owner", "per owner")):
            low, high = r[f"ci_{key}"]
            print(f"{design} {label}: {r[f'oe_{key}']:.5f} ({low:.5f} to {high:.5f})")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
