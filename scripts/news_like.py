"""The news-like signal and the refusal rates that rest on it, from the stored per-name tables.

    python3 -I scripts/news_like.py sets <out.json>    write the news-like names
    python3 -I scripts/news_like.py rates              write study/news-like-rates.csv
    python3 -I scripts/news_like.py rates --check      compare with the committed file, write nothing

A name is news-like if a Wikidata type of its item (P31) is a news or media type, or if Curlie lists
the site itself in a news category. No model is involved. The patterns are those of the first look,
study/probe-20261113/analyze.py, copied as they are.

Inputs (data/derived/): domaininfo-names.csv, wikidata-facts.csv, curlie-columns.csv.
"""
import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RATES = ROOT / "study" / "news-like-rates.csv"

NEWS = re.compile(r"news|newspaper|magazine|broadcast|television|radio|periodical|journal|tabloid|press agency|media", re.I)
# "media" also hits wiki, streaming, social and player labels, which are not news.
NOT_NEWS = re.compile(r"wikimedia|mediawiki|streaming media|social media|media player|multimedia|media file|media server", re.I)
# Whole path segments naming news or newspapers, listed from the segments that occur in the
# root matches (2026-11-13); generic media, multimedia, industry news and reviews are left out.
CNEWS = {"News", "News_and_Media", "Newspapers", "Breaking_News", "News_Agencies", "Financial_Newspapers",
         "Magazines_and_Newspapers", "Nachrichten_und_Medien", "Aktuelle_Nachrichten", "Wirtschaftsnachrichten",
         "Zeitungen", "Noticias", "Noticias_y_medios", "Noticias_y_publicaciones", "Periódicos",
         "Notícias_e_Media", "Notizie", "Notizie_e_Media", "Periodici", "Actualité", "Actualités",
         "Actualité_et_médias", "Actualités_et_médias", "Journaux", "Journaux_régionaux", "Nieuws",
         "Nieuws_en_Media", "Dag-_en_Nieuwsbladen", "Nyheter", "Nyheter_och_media", "Dagstidningar", "Aviser",
         "Lokalaviser", "Riksaviser", "Regionsaviser", "Aktualności_i_media", "Ştiri_şi_media", "Gazeteler",
         "Новости_и_СМИ", "ニュース", "ニュースとメディア", "新聞", "新聞與媒體"}

BANDS = (("1-1k", 1, 1000), ("1k-10k", 1001, 10000), ("10k-50k", 10001, 50000), ("50k-100k", 50001, 100000))
TYPES = ("university", "public university", "government agency")
SECOND = {"co", "com", "org", "net", "ac", "gov", "edu", "ne", "or", "go", "gob", "gouv", "nic", "in", "biz"}
PUBLIC = re.compile(r"(^|\.)(gov|edu|ac|gob|gouv|go|mil)(\.|$)")
MIN_SUFFIX = 40


def table(data, name):
    with open(Path(data) / "data" / "derived" / name, encoding="utf-8", newline="") as f:
        limit = csv.field_size_limit(1 << 24)  # a Curlie row can list thousands of categories
        try:
            return list(csv.DictReader(f))
        finally:
            csv.field_size_limit(limit)


def types(row):
    return {s for part in (row.get("wd_p31_label") or "").split(";") for s in part.split("|") if s}


def news_label(label):
    return bool(NEWS.search(label)) and not NOT_NEWS.search(label)


def news_path(path):
    return bool(CNEWS & set(path.split("/")))


def suffix(name):
    """The last label, or the last two for endings such as co.uk and gov.uk."""
    p = name.split(".")
    return ".".join(p[-2:]) if len(p) >= 3 and len(p[-1]) == 2 and p[-2] in SECOND else p[-1]


def sets(wikidata, curlie):
    wdnews = {r["domain"] for r in wikidata if any(news_label(x) for x in types(r))}
    cnews = {r["domain"] for r in curlie
             if r["cl_match_kind"] == "root" and any(news_path(p) for p in r["cl_cats"].split(";"))}
    return wdnews, cnews


def rates(names, wikidata, curlie):
    """Rows of group, band, names, refused."""
    refused = {r["name"] for r in names if r["can_fetch"] == "false"}
    rank = {r["name"]: int(r["rank"]) for r in names}
    wdnews, cnews = sets(wikidata, curlie)
    news = wdnews | cnews
    out = []

    def add(group, band, members):
        members = set(members)
        out.append({"group": group, "band": band, "names": len(members), "refused": len(members & refused)})

    groups = (("all", set(rank)), ("news-like", news), ("other", set(rank) - news))
    for label, members in groups:
        add(label, "all", members)
        for band, low, high in BANDS:
            add(label, band, (n for n in members if low <= rank[n] <= high))
    typed = {r["domain"]: types(r) for r in wikidata}
    for t in TYPES:
        add(f"wikidata: {t}", "all", (n for n, v in typed.items() if t in v))
    for end in ("gov", "edu"):
        add(f"ending: .{end}", "all", (n for n in rank if n.endswith("." + end)))
    by_suffix = {}
    for n in rank:
        by_suffix.setdefault(suffix(n), []).append(n)
    for s, members in sorted(by_suffix.items()):
        if PUBLIC.search(s) and len(members) >= MIN_SUFFIX:
            add(f"suffix: {s}", "all", members)
    item = {r["domain"] for r in wikidata if r["wd_qids"]}
    root = {r["domain"] for r in curlie if r["cl_match_kind"] == "root"}
    listed = {r["domain"] for r in curlie if r["cl_match_kind"]}
    add("covered: Wikidata, or Curlie for the site itself", "all", item | root)
    add("covered: no Wikidata and no Curlie match of any kind", "all", set(rank) - item - listed)
    add("label: transfermarkt", "all", (n for n in rank if n.split(".")[0] == "transfermarkt"))
    return out


def render(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, ["group", "band", "names", "refused"], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", default=str(ROOT), help="folder that holds data/ (default: this repository)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sets").add_argument("out")
    sub.add_parser("rates").add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    wikidata, curlie = table(a.data, "wikidata-facts.csv"), table(a.data, "curlie-columns.csv")
    if a.cmd == "sets":
        wdnews, cnews = sets(wikidata, curlie)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps({"wdnews": sorted(wdnews), "cnews": sorted(cnews)}), encoding="utf-8")
        return 0
    text = render(rates(table(a.data, "domaininfo-names.csv"), wikidata, curlie))
    if a.check:
        if not RATES.exists() or RATES.read_text(encoding="utf-8") != text:
            print(f"{RATES.relative_to(ROOT)} differs from the stored data", file=sys.stderr)
            return 1
        return 0
    RATES.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
