"""Number tags in the paper draft.

    python3 -I scripts/paper_numbers.py [paper/draft.md ...] [--list]

Every figure in the prose is tagged with the claim it comes from:

    [1,075]{c=W01}     a number from claim W01 of paper/claims.csv
    [418]{.lit}        a number that is not a result (an HTTP status, an RFC number)
    [[PLACEHOLDER A08: what will go here]]   a result still to come; its text is not checked

Checks, exit 1 on any failure:
1. Every tag names a claim id that exists in paper/claims.csv.
2. The tagged value appears, as the same token, in that claim's `claim` or `note` text, so a
   figure in the prose cannot drift from the claims list (and, through it, from the output).
3. No number is left untagged in the prose. Not counted as numbers: years (1990-2039),
   ISO dates (2026-11-12, 2026-11-12/13), "Figure N", "Section N", "Table N" (plural forms may
   list several: "Figures 1 and 2"), heading numbering ("## 1. "), the frame name "100k", identifiers whose digits follow a letter ("UT1"), text
   inside code spans, link targets, HTML comments and placeholders.
   Not caught (keep to the convention by hand): numbers written as words, counts shaped like a
   year, and anything marked {.lit}, which is never checked against a claim.
--list prints every tagged number with its claim, source and output (the final pass's work list)
and every placeholder.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

TAG = re.compile(r"\[([^\[\]]+)\]\{c=([A-Za-z0-9]+)\}")
LIT = re.compile(r"\[([^\[\]]+)\]\{\.lit\}")
PLACEHOLDER = re.compile(r"\[\[PLACEHOLDER ([A-Za-z0-9]+):[^\]]*\]\]")
STRIP = [
    re.compile(r"<!--.*?-->", re.S),             # HTML comments
    re.compile(r"`[^`\n]*`"),                    # code spans
    re.compile(r"\]\([^)\s]*\)"),                # link targets
    re.compile(r"\{#[^}]*\}"),                   # attributes such as {#fig:eu}
]
ALLOWED = [
    re.compile(r"\b(?:19[9]\d|20[0-3]\d)-\d{2}-\d{2}(?:/\d{2})?\b"),        # ISO dates
    re.compile(r"\b(?:19[9]\d|20[0-3]\d)\b"),                               # years
    re.compile(r"\b(?:Figure|Section|Table|Appendix) \d+\b(?![%.,]\d)"),
    re.compile(r"\b(?:Figures|Sections|Tables|Appendices) \d+(?:(?:, | and | to )\d+)*\b"),
    re.compile(r"^#+\s+\d+(?:\.\d+)*\.(?=\s)", re.M),                        # heading numbers
    re.compile(r"\b100k\b"),                                                # the frame name
]
# A digit not preceded by a letter, digit or underscore starts a number: "3k" and "1,075" are
# numbers, while identifiers such as "UT1" or "PY2NJ" are not.
NUMBER = re.compile(r"(?<![A-Za-z0-9_])\d")
COMMENT = re.compile(r"<!--.*?-->", re.S)


def load_claims(path):
    with open(path, newline="") as fh:
        return {r["id"]: r for r in csv.DictReader(fh)}


def token_in(value, text):
    """The value appears as a whole token: not inside a longer number or word, and a bare
    number does not match its percentage ("6" is not in "6%")."""
    v = value.strip()
    return re.search(r"(?<![\w.,])" + re.escape(v) + r"(?![\w%]|[.,]\d)", text) is not None


def check_text(text, claims):
    """Return (tags, placeholders, errors). tags: list of (line, id, value)."""
    tags, placeholders, errors = [], [], []
    line_of = lambda pos: text.count("\n", 0, pos) + 1
    blank = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    text = COMMENT.sub(blank, text)  # tags inside comments are documentation, not prose
    for m in TAG.finditer(text):
        ln, value, cid = line_of(m.start()), m.group(1), m.group(2)
        tags.append((ln, cid, value))
        row = claims.get(cid)
        if row is None:
            errors.append(f"line {ln}: tag names unknown claim {cid}")
        elif not token_in(value, (row.get("claim") or "") + " " + (row.get("note") or "")):
            errors.append(f"line {ln}: {value!r} is not in claim {cid}'s text")
    for m in PLACEHOLDER.finditer(text):
        ln, cid = line_of(m.start()), m.group(1)
        placeholders.append((ln, cid))
        if cid not in claims:
            errors.append(f"line {ln}: placeholder names unknown claim {cid}")
    # Blank out everything that is not prose, keeping line breaks for line numbers.
    rest = text
    for rx in [TAG, LIT, PLACEHOLDER, *STRIP, *ALLOWED]:
        rest = rx.sub(blank, rest)
    for m in re.finditer(r"\S+", rest):
        if NUMBER.search(m.group(0)):
            errors.append(f"line {line_of(m.start())}: untagged number {m.group(0)!r}")
    return tags, placeholders, errors


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", default=["paper/draft.md"])
    ap.add_argument("--claims", default="paper/claims.csv")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    claims = load_claims(a.claims)
    n_err = 0
    for f in a.files:
        tags, placeholders, errors = check_text(Path(f).read_text(), claims)
        print(f"{f}: {len(tags)} tagged numbers, {len(placeholders)} placeholders")
        if a.list:
            for ln, cid, value in tags:
                r = claims.get(cid, {})
                print(f"  {ln:>4} {cid:<5} {value:<16} {r.get('source', '?')} -> {r.get('output', '?')}")
            for ln, cid in placeholders:
                print(f"  {ln:>4} {cid:<5} PLACEHOLDER")
        for e in errors:
            print(f"FAIL  {f}: {e}")
        n_err += len(errors)
    print("OK" if not n_err else f"{n_err} failure(s)")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main())
