"""Citation keys in the paper against its bibliography.

    python3 -I scripts/paper_refs.py [paper/draft.md ...] [--bib paper/references.bib]

Checks, exit 1 on any failure:
1. Every key cited in the Markdown files (`[@key]`, `[-@key]`, `[see @a; @b]`, `@key` in running
   text, `@{key}`) is an entry of the bib file.
2. No citation is malformed: an `@` with no key after it, or a bib key written without its `@`.
   The second test covers only keys that hold a digit, since a plain word may be ordinary prose.
   A code fence that is never closed is an error too, since it hides where the prose starts again.
3. No key is in the bib file twice (case ignored), and every entry can be read. An `@` outside an
   entry and outside a `%` comment must start an entry, @comment, @preamble or @string.
4. Every entry says whether it was checked against its source, in exactly one of two fields:
       checked = {2026-12-07, https://...}    the date, and the URL or URLs fetched
       unchecked = {why the source could not be read}

Not read as citations: an `@` after a letter or digit (an e-mail address) or a backslash, `@fig:`
and `@tbl:` cross-references (the build resolves them), `@*`, and anything in code, HTML comments,
link targets and <autolinks>. An entry that nothing cites is allowed.
"""
import argparse
import re
import sys
from datetime import date
from pathlib import Path

# A fence's opening marks. A line with more backticks after them is an inline code span instead.
FENCE = r"`{3,}(?=[^`\n]*$)|~{3,}(?!~)"
# One pass, so that whichever of these opens first wins (a comment may hold backticks).
NOT_PROSE = re.compile(
    r"<!--.*?-->"                                                  # HTML comments
    r"|^ {0,3}(?P<f>" + FENCE + r")[^\n]*\n.*?^ {0,3}(?P=f)[`~]*[ \t]*$"         # fenced code
    r"|(?<!`)(?P<t>`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)(?P=t)(?!`)"              # code spans
    r"|^ {0,3}(?P<unclosed>" + FENCE + r")[^\n]*"                  # a fence with no end: its line only
    r"|(?<=\])\([^)\n]*\)"                                         # link targets
    r"|^ {0,3}\[[^\]^@\n][^\]@\n]*\]:[ \t]*\S+"                    # link definitions, not "[@key]:"
    r"|<[^<>\s]+>",                                                # autolinks
    re.S | re.M)
AT = re.compile(r"(?<![^\W_])(?<!\\)@")
# Pandoc's key: single punctuation marks only between word characters, so "@a." ends at "a".
KEY = re.compile(r"\{([^{}\s]+)\}|(\w(?:[:.#$%&\-+?<>~/]?\w)*)")
CROSSREF = re.compile(r"(?:fig|tbl):", re.I)
CHECKED = re.compile(r"(\d{4}-\d{2}-\d{2})(?:, https?://[^\s,]+)+")


def citations(text):
    """Return (cited, errors, prose). cited: list of (line, key); prose: text, the rest blanked."""
    cited, errors = [], []

    def blank(m):
        if m.group("unclosed"):
            line = text.count("\n", 0, m.start()) + 1
            errors.append(f"line {line}: code fence is never closed")
        return re.sub(r"[^\n]", " ", m.group(0))

    prose = NOT_PROSE.sub(blank, text)
    for m in AT.finditer(prose):
        line = prose.count("\n", 0, m.start()) + 1
        k = KEY.match(prose, m.end())
        if k is None:
            if not prose.startswith("*", m.end()):
                errors.append(f"line {line}: '@' with no citation key after it")
            continue
        key = k.group(1) or k.group(2)
        if not CROSSREF.match(key):
            cited.append((line, key))
    return cited, errors, prose


def bare_keys(prose, keys):
    """(line, key) for each bib key holding a digit that stands in the prose without its '@'."""
    return [(prose.count("\n", 0, m.start()) + 1, key)
            for key in keys if re.search(r"\d", key)
            for m in re.finditer(r"(?<![\w@{:./-])-?" + re.escape(key) + r"(?![\w-])", prose)]


def _value(text, pos):
    """Read one field value at pos: {..}, "..", or a bare word, joined by '#'. Return (value, end)."""
    parts = []
    while True:
        pos = re.compile(r"\s*").match(text, pos).end()
        opener = text[pos:pos + 1]
        if opener in ("{", '"'):
            depth, i = 0, pos + 1
            while i < len(text):
                c = text[i]
                if c == "\\":
                    i += 2
                    continue
                if depth == 0 and c == ("}" if opener == "{" else '"'):
                    break
                depth += (c == "{") - (c == "}")
                i += 1
            if i >= len(text):
                raise ValueError("unclosed value")
            parts.append(text[pos + 1:i])
            pos = i + 1
        else:
            m = re.compile(r"[^\s,{}\"#=]+").match(text, pos)
            if m is None:
                raise ValueError("field without a value")
            parts.append(m.group(0))
            pos = m.end()
        m = re.compile(r"\s*#").match(text, pos)
        if m is None:
            return " ".join("".join(parts).split()), pos
        pos = m.end()


def _entry(text, pos):
    """Read the fields after "@type{key" up to the closing brace. Return (fields, end)."""
    fields = {}
    while True:
        m = re.compile(r"\s*(,?)\s*(\}?)").match(text, pos)
        pos = m.end()
        if m.group(2):
            return fields, pos
        f = re.compile(r"([A-Za-z][\w-]*)\s*=").match(text, pos)
        if not m.group(1) or f is None:
            raise ValueError("expected ', field = value' or a closing brace")
        name = f.group(1).lower()
        if name in fields:
            raise ValueError(f"field {name} is given twice")
        fields[name], pos = _value(text, f.end())


def read_bib(text):
    """Return (entries, errors). entries: list of (line, key, fields), duplicates kept."""
    entries, errors, pos = [], [], 0
    start = re.compile(r"@\s*(?P<type>\w+)\s*\{\s*(?P<key>[^\s,{}=\"]*)")
    while at := re.compile(r"%[^\n]*|@").search(text, pos):
        pos = at.end()
        if at.group(0) != "@":
            continue
        line = text.count("\n", 0, at.start()) + 1
        m = start.match(text, at.start())
        if m is None:
            errors.append(f"line {line}: '@' does not start an entry: expected @type{{key, ...}}")
            continue
        pos = m.end()
        if m.group("type").lower() in ("comment", "string", "preamble"):
            try:
                pos = _value(text, text.index("{", m.start("type")))[1]
            except ValueError as e:
                errors.append(f"line {line}: cannot read @{m.group('type')}: {e}")
            continue
        key = m.group("key")
        if not key:
            errors.append(f"line {line}: entry without a key")
            continue
        try:
            fields, pos = _entry(text, pos)
        except ValueError as e:
            errors.append(f"line {line}: cannot read entry {key}: {e}")
            continue
        entries.append((line, key, fields))
    return entries, errors


def mark_error(fields):
    """Why the entry's checked/unchecked mark is wrong, or None."""
    if ("checked" in fields) == ("unchecked" in fields):
        return "has both checked and unchecked" if "checked" in fields else \
            "has neither checked nor unchecked"
    if "unchecked" in fields:
        return None if fields["unchecked"] else "unchecked gives no reason"
    m = CHECKED.fullmatch(fields["checked"])
    try:
        if m and date.fromisoformat(m.group(1)):
            return None
    except ValueError:
        pass
    return "checked is not '<YYYY-MM-DD>, <URL fetched>'"


def check_bib(text):
    """Return (entries, errors) with the duplicate and mark checks applied."""
    entries, errors = read_bib(text)
    seen = {}
    for line, key, fields in entries:
        if key.lower() in seen:
            errors.append(f"line {line}: key {key} is already used on line {seen[key.lower()]}")
        seen.setdefault(key.lower(), line)
        why = mark_error(fields)
        if why:
            errors.append(f"line {line}: entry {key} {why}")
    return entries, errors


def check_text(text, keys):
    """Return (cited, errors) for one Markdown text against the bib's keys."""
    cited, errors, prose = citations(text)
    errors += [f"line {ln}: cited key {k} is not in the bib file" for ln, k in cited if k not in keys]
    errors += [f"line {ln}: bib key {k} is written without its '@'" for ln, k in bare_keys(prose, keys)]
    return cited, errors


def read_text(path):
    """The file's text, or None when it is not UTF-8."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", default=["paper/draft.md"])
    ap.add_argument("--bib", default="paper/references.bib")
    a = ap.parse_args(argv)
    bib = read_text(a.bib)
    if bib is None:
        print(f"FAIL  {a.bib}: not UTF-8 text\n1 failure(s)")
        return 1
    entries, errors = check_bib(bib)
    unchecked = [(k, f["unchecked"]) for _, k, f in entries if "unchecked" in f]
    print(f"{a.bib}: {len(entries)} entries, {len(unchecked)} unchecked")
    for key, why in unchecked:
        print(f"  unchecked {key}: {why}")
    failures = [f"{a.bib}: {e}" for e in errors]
    keys = {k for _, k, _ in entries}
    for f in a.files:
        text = read_text(f)
        if text is None:
            failures.append(f"{f}: not UTF-8 text")
            continue
        cited, errors = check_text(text, keys)
        print(f"{f}: {len(cited)} citations of {len({k for _, k in cited})} keys")
        failures += [f"{f}: {e}" for e in errors]
    for e in failures:
        print(f"FAIL  {e}")
    print("OK" if not failures else f"{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
