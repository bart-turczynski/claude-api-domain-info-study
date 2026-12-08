"""Claims against their evidence.

    python3 -I scripts/claims_map.py [FILE ...] > paper/claims-map-report.md

paper_numbers.py checks that a tagged figure in the prose is in its claim's text. This script
checks the next link: paper/claims-map.csv says, for each number of paper/claims.csv, which
cell of which committed file it comes from, and the script reads that cell, rounds it and
compares. It never searches a file for the number. It prints a Markdown report; exit 1 on a
mismatch or an error, 0 otherwise (a tie is listed, not failed).

What must be mapped, or marked `hand`:
- every number in a `claim` text, as digits with their minus sign, or as a word: "two" to
  "twenty", "half", "third", "quarter", "tenth" and "single" (plurals such as "thirds" are not
  read). Not numbers: what paper_numbers.ALLOWED exempts (dates, years, "100k"), code spans, and
  digits that follow a letter ("UT1", "W04"). The hyphen of a range ("457-1,074") is no sign;
- every value a FILE tags ([1,075]{c=W01}), in the `claim` text or, when it is only there, in the
  `note`. "none", "zero" and "one" count when tagged. Each part of "144 of 303" is checked.
- every claim has at least one row, if only a `hand` row or a `label` row without a value.
FILE defaults to paper/draft.md, paper/supplement-methods.md and all of paper/tables/, those that
exist; in a folder, only *.md. A named file that does not exist is an error.

Columns of the map:
  id, where     the claim, and `claim` or `note`: the text the value stands in
  value, n      one number as printed there ("46%", "1,074", "seven"). n is its occurrence (1, 2,
                ...) and is required when the text has it more than once; `all` covers every one.
                A row with a name and no value is a helper for `derived` rows and ties.
  name          optional; how `derived` rows and `tie:` refer to the row
  kind          how file, filter and field are read (below)
  denominator   what a percentage or a fraction word is a share of; required for one that is
                read from a file
  rounding      `exact`, or `round` (half up, to the printed places; for "half", "third",
                "quarter" and "tenth", within 2.5 percentage points). `round tie:NAME` settles
                an exact tie with the named row
  evidence      `output` (written by a script), `plan` (a threshold, in the plan or rule that set
                it), `write-up` (the value is committed only in a document), `local copy` (a document here repeats a sibling repository's figure)
                or `hand`
  note          shown in the report beside a mismatch or a tie

Kinds. Every filter, label and template must match exactly once, aggregates aside.
  csv      filter `col=value;col=value`, field a column or arithmetic on columns of that one row
           (`refused/names`)
  agg      the same filter over one or more rows, `col=a|b` for several values; field is arithmetic
           on sum(x), min(x), max(x), count(), distinct(col), groups(col, k) (values of col
           with at least k rows) and means(x, col) (the sum over col's values of the mean of x)
  json     filter and field are joined as one path: `/primary` and `ci_site/0`
  table    filter `block >> row label`, field the column's header. Reads Markdown tables and the
           space-aligned tables of the .out files
  text     filter a block or empty, field a template: `{}` is the value, `{*}` any other number
  label    filter a block or empty, field a text that must be there: a band, a rule, a statement.
           In a .json file the filter is a path, and field the whole text at its end
  derived  field is arithmetic on named rows, with min, max and abs. No file
  hand     file is a path here or `repo:path@commit`, field the place in it a person reads
  A block starts at the one line that begins with the given text. It ends at the next heading of
  its level when that line is a Markdown heading, else at the next blank line.
  inside(x, low, high) gives x if it lies in the interval, outside(x, low, high) if it does not,
  and an error otherwise: for "the interval includes 1".

Numbers are exact fractions, never floats. When a stored decimal lies exactly halfway between two
printed values (2.945 at two places) it was rounded once already and cannot say which one is
right: that is a tie, unless the map names committed rows that settle it.

--siblings DIR also checks that each `repo:path@commit` exists in the clone under DIR.
"""
import argparse
import ast
import contextlib
import csv
import json
import operator
import os
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paper_numbers as pn  # noqa: E402
from paper_check import check_path  # noqa: E402

COLUMNS = ["id", "where", "value", "n", "name", "kind", "file", "filter", "field",
           "denominator", "rounding", "evidence", "note"]
KINDS = {"csv", "agg", "json", "table", "text", "label", "derived", "hand"}
EVIDENCE = {"output", "plan", "write-up", "local copy", "hand"}
DEFAULT_FILES = ["paper/draft.md", "paper/supplement-methods.md", "paper/tables"]
SIBLING = re.compile(r"^(?P<repo>[a-z0-9-]+):(?P<path>[^@\s]+)@(?P<commit>[0-9a-f]{7,40})"
                     r"(?: doi:10\.\d{4,9}/\S+)?$")

WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty".split())}
FRACTIONS = {"half": Fraction(1, 2), "third": Fraction(1, 3), "quarter": Fraction(1, 4),
             "tenth": Fraction(1, 10)}
ABOUT = Fraction(1, 40)                   # how far from "half" a rounded share may lie
WORDS.update(FRACTIONS, none=0, single=1)
TAGGED_ONLY = {"zero", "one", "none"}     # too common in prose to require when not tagged
DIGITS = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
WORD = r"\b(?:" + "|".join(sorted(WORDS, key=len, reverse=True)) + r")\b"
BAND = re.compile(r"(?<![A-Za-z0-9_])\d+k?-\d+k\b")                              # "1-1k"
SIGN = r"(?<![\w%)\]-])[-\u2212]"           # not the hyphen of "457-1,074" or "8.5%-9.7%"
ATOM = re.compile(BAND.pattern +
                  r"|(?:" + SIGN + r"|(?<![A-Za-z0-9_]))" + DIGITS + r"(?:%|k\b)?(?![A-Za-z0-9_])"
                  r"|" + WORD, re.I)
NUMBER = re.compile(r"([-+\u2212]?)(" + DIGITS + r")(%?)")
NUM = r"(?:[-\u2212]?" + DIGITS + r"%?|" + WORD + r")"


class MapError(Exception):
    """The map or the evidence cannot be read as the row says."""


@contextlib.contextmanager
def reading(name):
    """A file that is absent, not UTF-8, or broken CSV or JSON is a MapError that names it."""
    try:
        yield
    except (OSError, ValueError, csv.Error) as e:
        raise MapError(f"cannot read {name}: {e}") from None


# ---------------------------------------------------------------- numbers

class Val:
    """A fraction, and whether it rests only on whole numbers. A value read from a decimal was
    rounded when it was written, so only such a value can be a tie."""

    def __init__(self, x, whole):
        self.x, self.whole = Fraction(x), whole


def signed(m):
    """The number of a NUMBER match, with its sign."""
    return Fraction(m[2].replace(",", "")) * (-1 if m[1] in ("-", "\u2212") else 1)


def parse_number(text, words=False):
    """A stored cell as a Val. Missing, empty, nan, None and any other text are errors, never 0.
    Number words are read only in running text (`words`)."""
    if text is None:
        raise MapError("the evidence cell is missing")
    s = text.strip()
    if s.lower() in ("true", "false"):
        return Val(int(s.lower() == "true"), True)
    if words and s in WORDS:
        return Val(WORDS[s], s not in FRACTIONS)
    s = re.sub(r" \(n=[\d,]+\)$", "", s)
    m = NUMBER.fullmatch(s)
    if m:
        x = signed(m)
        return Val(x / 100 if m[3] else x, "." not in m[2] and not m[3])
    if re.fullmatch(r"[-+]?\d*\.?\d+[eE][-+]?\d+", s):
        return Val(Fraction(s), False)
    raise MapError(f"{s!r} is not a number" if s else "the evidence cell is empty")


def printed(value):
    """(number as printed, scale, places): "8.5%" is (8.5, 100, 1)."""
    v = value.strip().lower()
    if v in WORDS:
        return Fraction(WORDS[v]), 1, 0
    m = NUMBER.fullmatch(v)
    if not m:
        raise MapError(f"printed value {value!r} is not one number")
    return signed(m), 100 if m[3] else 1, len(m[2].partition(".")[2])


def compare(value, found, rounding):
    """`ok`, `mismatch` or `tie`."""
    want, scale, places = printed(value)
    x = found.x * scale
    if rounding == "exact":
        return "ok" if x == want else "mismatch"
    if value.lower() in FRACTIONS:
        return "ok" if abs(x - want) <= ABOUT else "mismatch"
    if x < 0:
        x, want = -x, -want         # a half rounds away from zero
    unit = 10 ** places
    low = (x * unit).__floor__()
    rest = x * unit - low
    if rest == Fraction(1, 2) and not found.whole:
        return "tie" if want * unit in (low, low + 1) else "mismatch"
    return "ok" if want * unit == low + (rest >= Fraction(1, 2)) else "mismatch"


def show(value, found):
    """The evidence at the printed scale, with up to two more places than are printed."""
    _, scale, places = printed(value)
    x = found.x * scale
    for d in range(0, places + 3):
        if (x * 10 ** d).denominator == 1:
            break
    s = f"{abs(round(x * 10 ** d)):0{d + 1}d}"
    s = (f"{int(s[:-d]):,}.{s[-d:]}" if d else f"{int(s):,}")
    return ("-" if x < 0 else "") + s + ("%" if scale == 100 else "")


# ---------------------------------------------------------------- arithmetic

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv}


def evaluate(expr, lookup, calls):
    """Arithmetic on names. lookup(name) gives a Val; calls maps a function to its
    number of arguments (None: one or more) and fn(nodes, ev)."""

    def ev(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return Val(node.value, True)
        if isinstance(node, ast.Name):
            return lookup(node.id)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            a, b = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Div) and b.x == 0:
                raise MapError(f"division by zero in {expr!r}")
            return Val(OPS[type(node.op)](a.x, b.x), a.whole and b.whole)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords):
            if node.func.id in ("inside", "outside") and len(node.args) == 3:
                x, low, high = (ev(a) for a in node.args)
                if (low.x <= x.x <= high.x) != (node.func.id == "inside"):
                    raise MapError(f"{float(x.x):g} is not {node.func.id} "
                                   f"{float(low.x):g} to {float(high.x):g}")
                return x
            if node.func.id in calls:
                n, fn = calls[node.func.id]
                if len(node.args) != n if n is not None else not node.args:
                    raise MapError(f"wrong number of arguments in {ast.unparse(node)!r}")
                return fn(node.args, ev)
        raise MapError(f"cannot evaluate {ast.unparse(node)!r}")

    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError:
        raise MapError(f"cannot parse {expr!r}") from None
    return ev(tree.body)


def column(node):
    if not isinstance(node, ast.Name):
        raise MapError("a column name is expected")
    return node.id


# ---------------------------------------------------------------- evidence files

class Evidence:
    """Reads located values from the files of one checkout."""

    def __init__(self, root):
        self.root, self.cache = Path(root), {}

    def path(self, rel):
        p = self.root / rel
        if not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise MapError(f"file {rel!r} is not a path in the repository")
        if not p.is_file():
            raise MapError(f"no file {rel}")
        return p

    def load(self, rel, how):
        if (rel, how) not in self.cache:
            p = self.path(rel)
            with reading(rel):
                if how == "csv":
                    with open(p, newline="", encoding="utf-8") as fh:
                        reader = csv.DictReader(fh)
                        head = reader.fieldnames or []
                        if len(set(head)) != len(head):
                            raise MapError(f"{rel} has two columns of the same name")
                        data = list(reader)
                elif how == "json":
                    # Numbers stay as written: no float ever rounds them.
                    data = json.loads(p.read_text(encoding="utf-8"), parse_float=str,
                                      parse_int=str, parse_constant=str)
                else:
                    data = p.read_text(encoding="utf-8").splitlines()
            self.cache[rel, how] = data
        return self.cache[rel, how]

    # csv and agg

    def rows(self, rel, filt):
        rows = self.load(rel, "csv")
        if not rows:
            raise MapError(f"{rel} has no rows")
        wanted = []
        for part in filter(None, filt.split(";")):
            col, eq, want = part.partition("=")
            if not eq or col not in rows[0]:
                raise MapError(f"no column for the filter {part!r} in {rel}")
            wanted.append((col, want.split("|")))
        rows = [r for r in rows if all(r[col] in want for col, want in wanted)]
        # Over the whole filter: one part may drop every row of a value that another part lists.
        missing = [f"{col}={w}" for col, want in wanted for w in want
                   if w not in {r[col] for r in rows}]
        if missing:
            raise MapError(f"the filter {filt!r} finds no row for {', '.join(missing)}")
        return rows

    @staticmethod
    def cell(row, col):
        if col not in row:
            raise MapError(f"no column {col!r}")
        try:
            return parse_number(row[col])
        except MapError as e:
            raise MapError(f"column {col}: {e}") from None

    def csv(self, rel, filt, field):
        rows = self.rows(rel, filt)
        if len(rows) != 1:
            raise MapError(f"the filter {filt!r} matches {len(rows)} rows, not one")
        return evaluate(field, lambda c: self.cell(rows[0], c), {})

    def agg(self, rel, filt, field):
        rows = self.rows(rel, filt)

        def each(node, over):
            return [evaluate(ast.unparse(node), lambda c, r=r: self.cell(r, c), {}) for r in over]

        def fold(fn):
            def call(args, _):
                vals = each(args[0], rows)
                return Val(fn(v.x for v in vals), all(v.whole for v in vals))
            return call

        def keyed(node):
            col, by = column(node), defaultdict(list)
            for r in rows:
                if not r.get(col):
                    raise MapError(f"column {col!r} is missing or empty")
                by[r[col]].append(r)
            return by

        def groups(args, ev):
            k = ev(args[1]).x
            return Val(sum(len(v) >= k for v in keyed(args[0]).values()), True)

        def means(args, _):
            total, whole = Fraction(0), True
            for over in keyed(args[1]).values():
                vals = each(args[0], over)
                total += sum(v.x for v in vals) / len(vals)
                whole = whole and all(v.whole for v in vals)
            return Val(total, whole)

        def no_column(c):
            raise MapError(f"column {c!r} outside sum(), min(), max() or means()")

        return evaluate(field, no_column, {
            "sum": (1, fold(sum)), "min": (1, fold(min)), "max": (1, fold(max)),
            "groups": (2, groups), "means": (2, means),
            "count": (0, lambda args, ev: Val(len(rows), True)),
            "distinct": (1, lambda args, ev: Val(len(keyed(args[0])), True))})

    # json

    def at(self, rel, path):
        node = self.load(rel, "json")
        for key in path.strip("/").split("/"):
            if isinstance(node, dict) and key in node:
                node = node[key]
            elif isinstance(node, list) and key.isdigit() and int(key) < len(node):
                node = node[int(key)]
            else:
                raise MapError(f"no {path} in {rel}")
        return node

    def json(self, rel, filt, field):
        path = filt.rstrip("/") + "/" + field
        node = self.at(rel, path)
        if not isinstance(node, str):
            raise MapError(f"{path} is not a number")
        return parse_number(node)

    # table, text and label

    def block(self, rel, anchor):
        lines = self.load(rel, "lines")
        if not anchor:
            return lines
        at = [i for i, s in enumerate(lines) if s.strip().startswith(anchor)]
        if len(at) != 1:
            raise MapError(f"the block {anchor!r} starts at {len(at)} lines, not one")
        start, level = at[0], re.match(r"#+(?= )", lines[at[0]])
        for end in range(start + 1, len(lines)):
            if level:
                head = re.match(r"#+(?= )", lines[end])
                if head and len(head[0]) <= len(level[0]):
                    return lines[start:end]
            elif not lines[end].strip():
                return lines[start:end]
        return lines[start:]

    def table(self, rel, filt, field):
        anchor, sep, label = (s.strip() for s in filt.partition(">>"))
        if not sep or not label:
            raise MapError("a table filter is `block >> row label`")
        lines, found, heads = self.block(rel, anchor), [], 0
        head = None

        def position():
            if head.count(field) != 1:
                raise MapError(f"the table has {head.count(field)} columns named {field!r}")
            return head.index(field)

        for s in lines:
            if s.lstrip().startswith("|"):
                cells = [c.strip().strip("*") for c in s.strip().strip("|").split("|")]
                if head is None:
                    head = cells
                    heads += field in head
                elif cells[0] == label and field in head and len(cells) == len(head):
                    found.append(cells[position()])
                continue
            words = s.split()
            if words[1:] and field in words[1:] and not any(NUMBER.fullmatch(w) for w in words):
                head, heads = words, heads + 1           # "group  names  refused ..."
            elif head and "|" not in s and len(words) >= len(head):
                k = len(head) - 1
                if " ".join(words[:-k]) == label and field in head:
                    found.append(words[-k:][position() - 1])
            elif not words:
                head = None
        if not heads:
            raise MapError(f"no table with a column {field!r} in {anchor!r}")
        if len(found) != 1:
            raise MapError(f"the row {label!r} is there {len(found)} times, not once")
        return parse_number(found[0])

    def find(self, rel, anchor, template):
        """The one match of a template in a block; white space matches any white space."""
        if template.count("{}") > 1:
            raise MapError("a template has one {}")
        rx = ""
        for part in re.split(r"(\{\}|\{\*\}|\s+)", template.strip()):
            rx += ({"{}": "(" + NUM + ")", "{*}": NUM}.get(part)
                   or (r"\s+" if part.isspace() else re.escape(part)))
        # Not inside a longer word, label ("non-EU, other") or number.
        rx = r"(?<![\w-])(?<!\d[.,])" + rx + r"(?![\w%]|[.,]\d)"
        hits = list(re.finditer(rx, "\n".join(self.block(rel, anchor))))
        if len(hits) != 1:
            raise MapError(f"{template!r} is there {len(hits)} times, not once")
        return hits[0]

    def text(self, rel, anchor, template):
        if "{}" not in template:
            raise MapError("a text template needs a {}")
        return parse_number(self.find(rel, anchor, template)[1], words=True)

    def label(self, rel, filt, text):
        if not rel.endswith(".json"):
            self.find(rel, filt, text)
        elif self.at(rel, filt) != text:
            raise MapError(f"the text at {filt} is not {text!r}")


# ---------------------------------------------------------------- claims and tags

def blanked(text):
    """The text without what is not a number. A rank band stays whole: its "100k" is no frame."""
    text = re.sub(r"`[^`\n]*`", lambda m: " " * len(m[0]), text)
    bands = [m.span() for m in BAND.finditer(text)]
    for rx in pn.ALLOWED:
        text = rx.sub(lambda m: m[0] if any(a <= m.start() and m.end() <= b for a, b in bands)
                      else " " * len(m[0]), text)
    return text


def atoms(text):
    """Every number of a claim or note: list of (start, end, printed, n-th of its spelling)."""
    seen, out = Counter(), []
    for m in ATOM.finditer(blanked(text)):
        key = m[0].lower()
        seen[key] += 1
        out.append((m.start(), m.end(), m[0], seen[key]))
    return out


def unread(text):
    """Digits that start a number but that no atom covers ("5xx")."""
    rest = blanked(text)
    for m in ATOM.finditer(rest):
        rest = rest[:m.start()] + " " * len(m[0]) + rest[m.end():]
    return [m[0] for m in re.finditer(r"\S+", rest) if pn.NUMBER.search(m[0])]


def token_spans(value, text):
    """Where a tagged value stands in a text, by paper_numbers.token_in's rule. "20.7" does not
    stand in "-20.7"."""
    rx = r"(?<![\w.,])(?<!" + SIGN + ")" + re.escape(value.strip()) + r"(?![\w%]|[.,]\d)"
    return [m.span() for m in re.finditer(rx, text)]


def needed(claims, tags):
    """{(id, where, spelling, n): reason} for each number that needs a row, and errors."""
    need, errors = {}, []
    for cid, row in claims.items():
        for _, _, v, n in atoms(row["claim"]):
            if v.lower() not in TAGGED_ONLY:
                need[cid, "claim", v.lower(), n] = "in the claim"
        errors += [(cid, v, "a number this script cannot read") for v in unread(row["claim"])]
    for f, line, cid, value in tags:
        if cid not in claims:
            errors.append((cid, value, f"{f} line {line} tags an unknown claim"))
            continue
        for where in ("claim", "note"):
            spans = token_spans(value, claims[cid].get(where) or "")
            if spans:
                break
        else:
            errors.append((cid, value, f"tagged in {f} line {line}, not in the claim or its note"))
            continue
        for a, b in spans:
            inside = [(v, n) for s, e, v, n in atoms(claims[cid][where]) if a <= s and e <= b]
            if not inside:
                errors.append((cid, value, f"tagged in {f} line {line}, holds no number"))
            for v, n in inside:
                need.setdefault((cid, where, v.lower(), n), f"tagged in {f} line {line}")
    return need, errors


# ---------------------------------------------------------------- the check

def check_hand(row, claim, ev, siblings):
    """A hand-checked row names a place; a sibling pin agrees with the claim's own."""
    if not row["file"] or not row["field"]:
        raise MapError("a hand row needs a file and the place in it to read")
    m = SIBLING.match(row["file"])
    if not m:
        if ":" in row["file"]:
            raise MapError(f"{row['file']!r} is not repo:path@commit")
        ev.path(row["file"])
        return
    cells = [SIBLING.match((claim.get(c) or "").strip()) for c in ("source", "output")]
    pins = {c["commit"] for c in cells if c and c["repo"] == m["repo"]}
    if pins and m["commit"] not in pins:
        raise MapError(f"pinned at {m['commit']}, the claim at {', '.join(sorted(pins))}")
    if siblings:
        reason = check_path(f"{m['repo']}:{m['path']}@{m['commit']}", ev.root, "HEAD", siblings)
        if reason:
            raise MapError(f"{row['file']}: {reason}")


def check(claims, rows, tags, root, siblings=None):
    """Return a list of (status, row or None, id, value, found, message), in map order.
    Status: ok, hand, tie, mismatch, error."""
    ev, out = Evidence(root), []
    need, errors = needed(claims, tags)
    named, memo = {}, {}
    for r in rows:
        if r["name"]:
            if r["name"] in named:
                out.append(("error", r, r["id"], r["value"], None, f"second row named {r['name']}"))
            named[r["name"]] = r

    def resolve(name):
        if name not in named:
            raise MapError(f"no row named {name!r}")
        if name not in memo:
            memo[name] = MapError(f"{name!r} refers to itself")
            try:
                memo[name] = locate(named[name])
            except MapError as e:
                memo[name] = MapError(f"{name}: {e}")
        if isinstance(memo[name], MapError):
            raise memo[name]
        return memo[name]

    def fold(fn):
        def call(args, evaluate_node):
            vals = [evaluate_node(a) for a in args]
            return Val(fn([v.x for v in vals]), all(v.whole for v in vals))
        return call

    def locate(r):
        if r["kind"] == "derived":
            if r["file"] or r["filter"]:
                raise MapError("a derived row has no file or filter")
            return evaluate(r["field"], resolve, {"min": (None, fold(min)), "max": (None, fold(max)),
                                                  "abs": (1, fold(lambda v: abs(*v)))})
        if r["kind"] not in ("csv", "agg", "json", "table", "text"):
            raise MapError(f"a {r['kind']} row holds no number")
        return getattr(ev, r["kind"])(r["file"], r["filter"], r["field"])

    def check_row(r):
        if r["kind"] not in KINDS:
            raise MapError(f"unknown kind {r['kind']!r}")
        if r["evidence"] not in EVIDENCE or (r["evidence"] == "hand") != (r["kind"] == "hand"):
            raise MapError(f"evidence {r['evidence']!r} does not fit kind {r['kind']}")
        if r["kind"] == "hand":
            check_hand(r, claims[r["id"]], ev, siblings)
            return "hand", None
        if r["kind"] == "label":
            if not r["field"] or "{" in r["field"]:
                raise MapError("a label row needs the text to find, without {}")
            if r["value"] and r["value"].lower() not in (
                    m[0].lower() for m in ATOM.finditer(r["field"])):
                raise MapError("the label does not contain the value")
            ev.label(r["file"], r["filter"], r["field"])
            return "ok", None
        if not r["value"]:
            if not r["name"]:
                raise MapError("a row without a value needs a name, or kind hand or label")
            resolve(r["name"])
            return "ok", None
        if (r["value"].endswith("%") or r["value"].lower() in FRACTIONS) and not r["denominator"]:
            raise MapError("a percentage or a fraction needs its denominator")
        m = re.fullmatch(r"(exact|round)(?: tie:(\w+))?", r["rounding"])
        if not m or (m[2] and m[1] == "exact"):
            raise MapError(f"unknown rounding rule {r['rounding']!r}")
        found = resolve(r["name"]) if r["name"] else locate(r)
        status = compare(r["value"], found, m[1])
        if m[2]:
            settled = resolve(m[2])       # read always, so that a broken reference shows
            if status == "tie":
                found, status = settled, compare(r["value"], settled, m[1])
        return status, found

    covered = {}
    for r in rows:
        cid, value = r["id"], r["value"]
        if cid not in claims:
            out.append(("error", r, cid, value, None, "no such claim"))
            continue
        if value:
            spots = [k for k in ((cid, r["where"], v.lower(), n) for _, _, v, n in
                                 atoms(claims[cid].get(r["where"]) or "")) if k[2] == value.lower()]
            if r["n"].isdigit():
                spots = [k for k in spots if k[3] == int(r["n"])]
            elif r["n"] not in ("", "all") or (len(spots) > 1 and not r["n"]):
                out.append(("error", r, cid, value, None,
                            f"in the {r['where']} {len(spots)} times: n must say which"))
                for k in spots:
                    covered.setdefault(k, r)
                continue
            if not spots:
                out.append(("error", r, cid, value, None,
                            f"not a number of the {r['where'] or '(no where)'} text"))
                continue
            twice = [k for k in spots if k in covered]
            if twice:
                out.append(("error", r, cid, value, None, "mapped twice"))
                continue
            covered.update(dict.fromkeys(spots, r))
        try:
            status, found = check_row(r)
            out.append((status, r, cid, value, found, r["note"]))
        except MapError as e:
            out.append(("error", r, cid, value, None, str(e)))
    for (cid, where, v, n), reason in need.items():
        if (cid, where, v, n) not in covered:
            out.append(("error", None, cid, v, None, f"no map row (occurrence {n} in the {where}; "
                                                     f"{reason})"))
    mapped = {r["id"] for r in rows}
    out += [("error", None, c, "", None, "no map row for this claim")
            for c in claims if c not in mapped]
    out += [("error", None, cid, v, None, msg) for cid, v, msg in errors]
    return out


# ---------------------------------------------------------------- input and report

def load_claims(path):
    with reading(path):
        if b"\0" in Path(path).read_bytes():
            raise ValueError("it holds a NUL byte")
        try:
            claims = pn.load_claims(path)
        except KeyError:
            raise ValueError("it has no column id") from None
        if not claims or any(r.get("claim") is None for r in claims.values()):
            raise ValueError("it has no rows, or a row without a claim")
    return claims


def load_map(path):
    with reading(path), open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows, columns = list(reader), reader.fieldnames
    if columns != COLUMNS:
        raise MapError(f"{path}: the columns must be {','.join(COLUMNS)}")
    if not rows:
        raise MapError(f"{path} has no rows")
    for i, r in enumerate(rows, 1):
        if None in r or None in r.values():
            raise MapError(f"{path}: row {i} ({r['id']}) has the wrong number of columns")
        for k in r:
            r[k] = r[k].strip()
    return rows


def text_files(root, named):
    """The files to read tags from: the named ones, or the default ones that exist."""
    out = []
    for f in named or DEFAULT_FILES:
        p = Path(root) / f
        if p.is_dir():
            out += sorted(q for q in p.rglob("*.md") if q.is_file())
        elif p.is_file():
            out.append(p)
        elif named:
            raise MapError(f"no file {f}")
    return out


def read_tags(root, files):
    tags, counts = [], []
    for p in files:
        name = os.path.relpath(p, root)
        with reading(name):
            text = p.read_text(encoding="utf-8")
        found = pn.check_text(text, {})[0]
        tags += [(name, line, cid, value) for line, cid, value in found]
        counts.append((name, len(found)))
    return tags, counts


def place(r):
    if r["kind"] == "derived":
        return f"`{r['field']}` (named rows of the map)"
    tie = r["rounding"].partition("tie:")[2]
    return (f"`{r['file']}`: " + ", ".join(f"`{s}`" for s in (r["filter"], r["field"]) if s)
            + (f"; a tie there is settled by the map's row `{tie}`" if tie else ""))


def report(claims, results, counts):
    md = lambda s: s.replace("|", "\\|").replace("\n", " ")
    by = defaultdict(list)
    for res in results:
        by[res[0]].append(res)
    values = [r for r in results if r[1] is not None and r[3]]
    ev = Counter(r[1]["evidence"] for r in values if r[0] != "error")
    hand_only = [c for c in claims
                 if {r[1]["evidence"] for r in results if r[1] and r[2] == c} == {"hand"}]
    out = [
        "# Claims against their evidence", "",
        "Written by `python3 -I scripts/claims_map.py > paper/claims-map-report.md`; do not edit by "
        "hand. The map is `paper/claims-map.csv`; the script's header explains it.", "",
        'Numbers are read as digits and as these words: "two" to "twenty", "half", "third", '
        '"quarter", "tenth" and "single"; "zero", "one" and "none" only when tagged.', "",
        f"- Claims: {len(claims)}, of which {len(hand_only)} only a person can check.",
        f"- Mapped values: {len(values)}. Read from a script's output: {ev['output']}; from the "
        f"plan or rule that set it: {ev['plan']}; from a "
        f"write-up only: {ev['write-up']}; from a local copy of a sibling repository's figure: "
        f"{ev['local copy']}; hand-checked: {ev['hand']}.",
        *(f"- Tags read in `{f}`: {n}." for f, n in counts),
        f"- Result: {len(by['mismatch'])} mismatch(es), {len(by['tie'])} tie(s), "
        f"{len(by['error'])} error(s).", ""]
    for status, title, intro in (
            ("mismatch", "Mismatches", "The claim's number is not what the evidence gives."),
            ("tie", "Ties", "The stored value lies exactly halfway between two printed values. It "
             "was rounded when it was stored, so it cannot decide the last digit.")):
        out += [f"## {title}", ""]
        if not by[status]:
            out += ["None.", ""]
            continue
        out += [intro, "", "| Claim | Printed | Evidence | Where | Note |", "|---|---|---|---|---|"]
        for _, r, cid, value, found, note in by[status]:
            out.append(f"| {cid} | {value} | {show(value, found)} | {md(place(r))} | {md(note)} |")
        out.append("")
    out += ["## Errors", ""]
    out += [f"- {cid or '(no id)'} {value}: {md(msg)}".replace(" :", ":")
            for _, _, cid, value, _, msg in by["error"]] or ["None."]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="texts to read tags from, relative to --repo")
    ap.add_argument("--repo", default=os.getcwd())
    ap.add_argument("--claims", default="paper/claims.csv")
    ap.add_argument("--map", default="paper/claims-map.csv")
    ap.add_argument("--siblings", help="also check sibling references in the clones under this folder")
    a = ap.parse_args(argv)
    root = Path(a.repo)
    try:
        claims = load_claims(root / a.claims)
        rows = load_map(root / a.map)
        tags, counts = read_tags(root, text_files(root, a.files))
    except MapError as e:
        print(f"claims_map: {e}", file=sys.stderr)
        return 2
    siblings = Path(a.siblings).expanduser() if a.siblings else None
    results = check(claims, rows, tags, root, siblings)
    print(report(claims, results, counts), end="")
    return 1 if any(r[0] in ("mismatch", "error") for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
