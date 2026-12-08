"""Build the paper draft to HTML and PDF. Needs pandoc, xelatex, Rscript and qpdf.

    python3 -I scripts/paper_build.py [--mode review|release] [--to html,pdf]

Writes paper/build/paper-<mode>.html and .pdf (gitignored). scripts/paper_filter.lua strips the
number tags, numbers figures and tables and resolves @fig:id and @tbl:id.

A line holding only `<!-- include: tables/x.md -->` is replaced by that file; the path is relative to
the draft's folder, and an included file may include others.

Both modes fail on: a bracketed span that is not a number tag, an unclosed or nested comment, raw HTML
or LaTeX (pandoc drops it from the other format), a missing include, a supplement-methods.md that
nothing includes, an unknown or duplicate figure or table id, an unknown citation key, a draft without
text, any pandoc warning.
Review mode lists these and builds anyway; release mode fails on them:
- every [[PLACEHOLDER ID: ...]], shown in bold in the output, and any other "[[" that does not open a
  tagged number
- a hand-typed "Figure N", "Fig. N" or "Table N", which does not follow the numbering
Citations come from references.bib beside the draft, when that file exists.

The draft's front matter (title, author, subject, keywords, lang, contact, rights, license-url) is the
only source of the metadata. The PDF gets it in its Info dictionary and XMP (hyperref, hyperxmp), the HTML
in its head, without the contact. The built PDF is read back with qpdf, and any difference stops the build.
"""
import argparse
import html
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paper_numbers import COMMENT, LIT, PLACEHOLDER, TAG  # noqa: E402

REPO = HERE.parent
DIRECTIVE = re.compile(r"<!-- include: (\S+) -->")
INCLUDE_LIKE = re.compile(r"<!--\s*include\b", re.I)
SPACE = r"(?:\s|\\ |&nbsp;|&#160;|&#xa0;)"  # \s includes a typed no-break space
TYPED_REF = re.compile(rf"\b(?:(?:fig(?:ure)?|table)s?{SPACE}+|figs?\.{SPACE}*)\[?\d+", re.I)
SUPPLEMENT = "supplement-methods.md"


class BuildError(Exception):
    """A list of messages that stop the build."""


# Print only: captions as wide as the text, tables one size smaller, figures close to their text.
LAYOUT = r"""\usepackage{etoolbox}
\usepackage{longtable}
\setlength{\LTcapwidth}{\textwidth}
\AtBeginEnvironment{longtable}{\small}
\renewcommand{\topfraction}{0.9}
\renewcommand{\bottomfraction}{0.8}
\renewcommand{\textfraction}{0.07}
\renewcommand{\floatpagefraction}{0.8}"""

# The hyperref and hyperxmp names of the fields that pandoc does not write itself. Pandoc would write lang,
# but also load babel, which turns hyphenation off here; the filter takes lang out of the LaTeX.
XMP_KEYS = {"lang": "pdflang", "contact": "pdfcontactemail", "rights": "pdfcopyright", "license-url": "pdflicenseurl"}
FIELDS = ("title", "subject", *XMP_KEYS)
LISTS = ("author", "keywords")
RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
DC = "{http://purl.org/dc/elements/1.1/}"
XMP_RIGHTS = "{http://ns.adobe.com/xap/1.0/rights/}"
PDF_NS = "{http://ns.adobe.com/pdf/1.3/}"
IPTC = "{http://iptc.org/std/Iptc4xmpCore/1.0/xmlns/}"


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def expand(path, root, seen=(), files=None):
    """Return (text with includes replaced, {name: own text} of every file read)."""
    files = {} if files is None else files
    path = path.resolve()
    name = path.relative_to(root).as_posix()
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        raise BuildError([f"{name}: not UTF-8 text, at byte {e.start}"])
    if seen and text.startswith("---\n"):
        raise BuildError([f"{name}: an included file may not have front matter"])
    files[name] = text
    out, last = [], 0
    for m in COMMENT.finditer(text):
        if not INCLUDE_LIKE.match(m.group(0)):
            continue
        where = f"{name}:{line_of(text, m.start())}"
        d = DIRECTIVE.fullmatch(m.group(0))
        before = text[text.rfind("\n", 0, m.start()) + 1:m.start()]
        after = text[m.end():].split("\n", 1)[0]
        if not d or before or after.strip():
            raise BuildError([f"{where}: an include is `<!-- include: path -->`, alone on its line"])
        target = (root / d.group(1)).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            raise BuildError([f"{where}: no file to include at {d.group(1)}"])
        if target == path or target in seen:
            raise BuildError([f"{where}: {d.group(1)} includes itself"])
        out += [text[last:m.start()], "\n", expand(target, root, (*seen, path), files)[0], "\n"]
        last = m.end()
    return "".join(out) + text[last:], files


def check_source(name, text):
    """Return (errors, pending): errors stop both modes, pending stops release mode only."""
    blank = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    at = lambda m: f"{name}:{line_of(text, m.start())}"
    errors = [f"{at(m)}: '<!--' inside a comment; is the comment closed?"
              for m in COMMENT.finditer(text) if "<!--" in m.group(0)[4:]]
    text = COMMENT.sub(blank, text)  # tags inside comments are documentation, not prose
    errors += [f"{at(m)}: {m.group(0)!r} without its other half" for m in re.finditer("<!--|-->", text)]
    errors += [f"{at(m)}: malformed number tag"
               for m in re.finditer(r"\]\{|\{\s*c\s*=", LIT.sub(blank, TAG.sub(blank, text)))]
    pending = [f"{at(m)}: {' '.join(m.group(0).split())}" for m in PLACEHOLDER.finditer(text)]
    rest = PLACEHOLDER.sub(blank, text)
    pending += [f"{at(m)}: '[[' that is not a well-formed placeholder"
                for m in re.finditer(r"\[\[", LIT.sub(blank, TAG.sub(blank, rest)))]
    pending += [f"{at(m)}: hand-typed {' '.join(m.group(0).split())!r}, use @fig:id or @tbl:id"
                for m in TYPED_REF.finditer(rest)]
    return errors, pending


def mark_placeholders(text):
    """Turn each placeholder into a span the filter shows in bold."""
    return PLACEHOLDER.sub(lambda m: m.group(0)[1:-1] + "{.placeholder}", text)


def run(cmd, **kw):
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, encoding="utf-8", **kw)
    except FileNotFoundError:
        raise BuildError([f"{cmd[0]} is not installed"])
    if r.returncode:
        raise BuildError([f"{cmd[0]}: {(r.stderr or r.stdout).strip()}"])
    return r.stdout


def plain(node):
    """The text of a pandoc metadata value or inline, without footnotes."""
    if isinstance(node, list):
        return "".join(map(plain, node))
    kind, c = node["t"], node.get("c")
    if kind in ("Space", "SoftBreak", "LineBreak"):
        return " "
    if kind == "Quoted":
        marks = "\u2018\u2019" if c[0]["t"] == "SingleQuote" else "\u201c\u201d"
        return marks[0] + plain(c[1]) + marks[1]
    if kind in ("Note", "RawInline", "RawBlock"):  # the filter refuses raw markup
        return ""
    if kind in ("Str", "MetaString"):
        return c.replace("\u00a0", " ")  # pandoc puts one after "vs."; the PDF has a plain space
    if kind in ("Code", "Math", "Span", "Cite", "Link"):
        return c[1] if isinstance(c[1], str) else plain(c[1])
    return plain(c)


def metadata(source):
    """The front matter's metadata fields as text: {field: string, or list of strings}."""
    meta = json.loads(run(["pandoc", "--from=markdown", "--to=json"], input=source))["meta"]
    out = {k: plain(meta[k]) for k in FIELDS if k in meta}
    for k in LISTS:
        if k in meta:
            out[k] = [plain(v) for v in meta[k]["c"]] if meta[k]["t"] == "MetaList" else [plain(meta[k])]
    # hyperxmp splits authors and keywords at commas and corrupts "_" in the license URL.
    marks = {"author": ",", "keywords": ",", "license-url": "_"}
    bad = [f"front matter: {k} may not hold {m.group(0)!r}: {v}" for k in (*XMP_KEYS, *LISTS) if k in out
           for v in (out[k] if k in LISTS else [out[k]])
           for m in [re.search(rf"[\\\\{{}}$&#^%~{marks.get(k, '')}]", v)] if m]
    if bad:
        raise BuildError(bad)
    return out


def pdf_header(meta):
    """LaTeX for the preamble: the layout and the metadata that pandoc does not write itself."""
    tex = lambda v: v.replace("_", r"\_")
    keys = "".join(f",\n  {key}={{{tex(meta[k])}}}" for k, key in XMP_KEYS.items() if k in meta)
    out = [LAYOUT, r"\usepackage{hyperref}", r"\usepackage{hyperxmp}",
           # keeppdfinfo: hyperxmp otherwise drops the author and the keywords from the Info dictionary.
           f"\\hypersetup{{keeppdfinfo,pdfsource={{}},pdfdisplaydoctitle=true{keys}}}"]
    # Pandoc puts each keyword in quotes and ";" between authors, which hyperxmp does not split; and hyperxmp
    # 5.13 turns "_" in a list into a space.
    lists = {k: tex(", ".join(meta[k])) for k in LISTS if k in meta}
    out += [r"\makeatletter", r"\AtBeginDocument{%"]
    if "keywords" in lists:
        out.append(f"  \\hypersetup{{pdfkeywords={{{lists['keywords']}}}}}%")
    out += [f"  \\hyxmp@pdfstringdef\\hyxmp@pdf{k}{{{v}}}%" for k, v in lists.items()]
    return "\n".join([*out, "}", r"\makeatother"])


def html_header(meta):
    """Meta tags for the fields that pandoc's template leaves out."""
    tags = (("description", "subject"), ("dcterms.rights", "rights"), ("dcterms.license", "license-url"))
    return "\n".join(f'<meta name="{name}" content="{html.escape(meta[k])}" />' for name, k in tags if k in meta)


def read_pdf(path):
    """Read a PDF's metadata with qpdf: {place: value}, None where the PDF has none."""
    def obj(ref):
        ref = ref.removesuffix(" 0 R")
        data = json.loads(run(["qpdf", "--json", "--json-key=qpdf", f"--json-object={ref}", path]))["qpdf"][1]
        return next(iter(data.values()))["value"]
    text = lambda d, k: d[k].removeprefix("u:") if k in d else None
    trailer = obj("trailer")
    root, info = obj(trailer["/Root"]), obj(trailer["/Info"]) if "/Info" in trailer else {}
    xmp = ET.Element("none")
    if "/Metadata" in root:
        ref = root["/Metadata"].removesuffix(" 0 R")
        try:
            xmp = ET.fromstring(run(["qpdf", f"--show-object={ref}", "--filtered-stream-data", path]).strip())
        except ET.ParseError as e:
            raise BuildError([f"{path.name}: the XMP is not well-formed XML: {e}"])
    items = lambda tag: [li.text for li in xmp.findall(f".//{DC}{tag}//{RDF}li")] or None
    return {**{f"Info {k}": text(info, f"/{k}") for k in ("Title", "Author", "Subject", "Keywords")},
            "Lang": text(root, "/Lang"),
            "DisplayDocTitle": root.get("/ViewerPreferences", {}).get("/DisplayDocTitle"),
            **{f"dc:{t}": items(t) for t in ("title", "creator", "description", "subject", "language", "rights")},
            "pdf:Keywords": xmp.findtext(f".//{PDF_NS}Keywords"),
            "xmpRights:WebStatement": xmp.findtext(f".//{XMP_RIGHTS}WebStatement"),
            "CiEmailWork": xmp.findtext(f".//{IPTC}CiEmailWork")}


def check_pdf(path, meta):
    """Stop the build when the PDF's metadata differs from the front matter."""
    one = lambda k: [meta[k]] if k in meta else None
    words = ", ".join(meta["keywords"]) if "keywords" in meta else None
    want = {"Info Title": meta.get("title"), "Info Author": "; ".join(meta.get("author", [])) or None,
            "Info Subject": meta.get("subject"), "Info Keywords": words, "Lang": meta.get("lang"),
            "DisplayDocTitle": True, "dc:title": one("title"), "dc:creator": meta.get("author"),
            "dc:description": one("subject"), "dc:subject": meta.get("keywords"), "dc:language": one("lang"),
            "dc:rights": one("rights"), "pdf:Keywords": words, "xmpRights:WebStatement": meta.get("license-url"),
            "CiEmailWork": meta.get("contact")}
    got = read_pdf(path)
    bad = [f"{path.name}: {k} is {got[k]!r}, the front matter gives {v!r}" for k, v in want.items()
           if (got[k] or None) != v]
    if bad:
        raise BuildError(bad)


def build(draft, out, mode, formats):
    """Build the draft; return (written paths, pending messages, included file names)."""
    draft, out = Path(draft).resolve(), Path(out).resolve()
    root = draft.parent
    targets = {f: out / f"paper-{mode}.{f}" for f in formats}
    for t in targets.values():
        t.unlink(missing_ok=True)  # a refused build must not leave an older one behind
    text, files = expand(draft, root)
    errors, pending = [], []
    for name, own in files.items():
        e, p = check_source(name, own)
        errors += e
        pending += p
    if (root / SUPPLEMENT).exists() and SUPPLEMENT not in files:
        errors.append(f"{SUPPLEMENT} exists but nothing includes it")
    if mode == "release":
        errors += pending
    if errors:
        raise BuildError(errors)

    cmd = ["pandoc", "--from=markdown", "--standalone", "--fail-if-warnings", f"--resource-path={root}",
           f"--lua-filter={HERE / 'paper_filter.lua'}"]
    bib = root / "references.bib"
    if bib.exists():
        cmd += ["-M", "paper-bib=true", "--citeproc", f"--bibliography={bib}"]
        if "{#refs" not in text:
            cmd += ["-M", "reference-section-title=References"]
    source = mark_placeholders(text)
    meta = metadata(text)
    extra = {"html": ["--embed-resources", "--wrap=none", "-V", f"lang={meta.get('lang', 'en')}",
                      "-V", f"header-includes={html_header(meta)}"],
             "pdf": ["--pdf-engine=xelatex", "-V", "geometry:margin=1in", "-V", f"header-includes={pdf_header(meta)}",
                     "-M", f"paper-figures={out / 'figures'}"]}
    out.mkdir(parents=True, exist_ok=True)
    try:
        if "pdf" in formats and ".svg" in text:
            for old in (out / "figures").glob("*.pdf"):
                old.unlink()  # a figure that is no longer drawn must not build
            run(["Rscript", "scripts/paper_figures.R", out / "figures", "pdf"], cwd=REPO)
        for f in formats:
            run([*cmd, *extra[f], "-o", targets[f]], input=source)
        if "pdf" in formats:
            check_pdf(targets["pdf"], meta)
    except BuildError:
        for t in targets.values():
            t.unlink(missing_ok=True)
        raise
    return [targets[f] for f in formats], pending, list(files)[1:]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the paper draft to HTML and PDF.")
    ap.add_argument("--mode", choices=["review", "release"], default="review")
    ap.add_argument("--to", default="html,pdf", help="html, pdf or html,pdf (default)")
    ap.add_argument("--draft", default=REPO / "paper" / "draft.md")
    ap.add_argument("--out", default=REPO / "paper" / "build")
    a = ap.parse_args(argv)
    formats = a.to.split(",")
    if not set(formats) <= {"html", "pdf"}:
        ap.error("--to takes html, pdf or html,pdf")
    try:
        written, pending, included = build(a.draft, a.out, a.mode, formats)
    except BuildError as e:
        for msg in e.args[0]:
            print(f"FAIL  {msg}")
        return 1
    for name in included:
        print(f"included  {name}")
    for msg in pending:
        print(f"PENDING  {msg}")
    for path in written:
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
