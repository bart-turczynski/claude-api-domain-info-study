#!/usr/bin/env python3
"""Recount F03 and W13 from news-ai-access's domain_info run of 2026-11-10.

usage: python3 -I news_roots.py <news-ai-access clone> <public_suffix_list.dat> > news_roots.out

Reads data/raw/domaininfo-2026-11-10/answers.tsv and data/derived/frame.csv, neither of them
tracked there, and prints their sha256. The first must match data/raw/domaininfo-2026-11-10.sha256.
The Public Suffix List is the study's copy, data/raw/psl-20261113/public_suffix_list.dat.
"""
import collections
import csv
import hashlib
import sys

ANSWERS = "data/raw/domaininfo-2026-11-10/answers.tsv"
ANSWERS_SHA256 = "fd28ba9089b6346ab82db79e3acf345d5e6168e08e325109322a4e861c57bbe1"
FRAME = "data/derived/frame.csv"
COUNTRIES = "FRA DEU GBR ESP POL CAN USA RUS NOR CHN VNM BGD".split()


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def suffixes(path):
    rules = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("//"):
                rules.add(".".join(p if p.isascii() else p.encode("idna").decode() for p in line.split(".")))
    return rules


def root(host, rules):
    """The registrable root of a host, or None when the host is itself a public suffix."""
    p = host.split(".")
    for i in range(len(p)):
        if "!" + ".".join(p[i:]) in rules:
            return ".".join(p[i:])
        if ".".join(p[i:]) in rules or ".".join(["*"] + p[i + 1:]) in rules:
            return ".".join(p[i - 1:]) if i else None
    return ".".join(p[-2:])


def main(clone, psl):
    print(f"{ANSWERS} sha256 {sha256(f'{clone}/{ANSWERS}')}")
    print(f"{FRAME} sha256 {sha256(f'{clone}/{FRAME}')}")
    print(f"public_suffix_list.dat sha256 {sha256(psl)}")
    if sha256(f"{clone}/{ANSWERS}") != ANSWERS_SHA256:
        sys.exit("the answers are not those of the run's manifest")
    with open(f"{clone}/{ANSWERS}", encoding="utf-8", newline="") as f:
        refused = {r["name"]: r["can_fetch"] == "FALSE"
                   for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r["final"] == "TRUE"}
    rules = suffixes(psl)
    roots = {h: root(h, rules) for h, no in refused.items() if no}
    subs = {h: r for h, r in roots.items() if r and r != h}
    print(f"\nF03: {sum(not refused[r] for r in subs.values())} of {len(subs):,} refused subdomains had an allowed root")

    values = collections.defaultdict(set)
    with open(f"{clone}/{FRAME}", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            # Blank rows say nothing, so a root with a blank and one country has one country.
            values[r["root"]].update({r["pub_country"].upper()} - {""})
    asked = {k: v for k, v in values.items() if k in refused}
    one = {k: next(iter(v)) for k, v in asked.items() if len(v) == 1}
    n = collections.Counter(one.values())
    x = collections.Counter(c for k, c in one.items() if refused[k])
    print(f"\nW13: frame roots asked: {len(asked):,}; with no pub_country {sum(not v for v in asked.values()):,}, "
          f"with several {sum(len(v) > 1 for v in asked.values()):,}, both left out")
    print(f"  with exactly one: {len(one):,}, refused {sum(x.values()):,} ({sum(x.values()) / len(one):.2%})")
    for c in COUNTRIES:
        print(f"  {c}: {n[c]:,}, refused {x[c]:,} ({x[c] / n[c]:.1%})")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
