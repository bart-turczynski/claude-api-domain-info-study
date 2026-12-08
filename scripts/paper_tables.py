"""Tables for the paper, built from committed outputs.

    python3 -I scripts/paper_tables.py            # write paper/tables/*.md
    python3 -I scripts/paper_tables.py --check    # compare with the committed files, write nothing
    python3 -I scripts/paper_tables.py --notes    # print the claim notes as JSON

Writes paper/tables/rates.md, countries.md and overlap.md. Every value is read from a
committed file. A value a claim states is tagged with the claim id, as the prose does:
[1,075]{c=W01}. Check the tags against paper/claims.csv with:
    python3 -I scripts/paper_numbers.py paper/tables/rates.md paper/tables/countries.md paper/tables/overlap.md --claims paper/claims.csv

The draft holds one include line per table, alone on its line, at the table's place:
    <!-- include: tables/countries.md -->
The table text lives only in paper/tables/. Expanding the include is the draft build's job,
not this script's.

Sources:
  study/news-like-rates.csv                     W01 and W02 rates, W03 row
  study/ut1-categories-bands.csv                W02 counts, all names, kind either; band counts for O/E
  study/ut1-categories.csv                      W04 to W07 counts, kind root; stored O/E as a check
  study/country-pooling.csv                     W11b counts and eligibility flags, level country
  study/country-rule.md                         W11b floors (heading of rule 2)
  study/deal-comparison/full-100k/results.json  L08 overlap rows

A rate is computed from counts. Rates are never taken from a rounded rate column. An O/E is computed from the
band counts too: rounding the stored three-decimal ratio again can round twice.

Rebuild: python3 -I scripts/paper_tables.py ; running it twice leaves git diff clean.
Exit status: 0 on success, 1 when --check finds a committed table that differs, 2 when a
source file is missing, unreadable, or does not have the shape this script reads.
"""
import argparse
import csv
import io
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TABLES = REPO / "paper" / "tables"

NEWS_RATES = "study/news-like-rates.csv"
BANDS = "study/ut1-categories-bands.csv"
UT1 = "study/ut1-categories.csv"
POOL = "study/country-pooling.csv"
RULE = "study/country-rule.md"
OVERLAP = "study/deal-comparison/full-100k/results.json"

PUBLIC_GROUPS = ("wikidata: university", "wikidata: public university", "wikidata: government agency",
                 "ending: .gov", "ending: .edu")
BAND_1K = "1-1000"
BAND_50K = "50001-100000"
DASH = "–"  # en dash: a group the table reports no figure for

BANDS_COLUMNS = ("category", "kind", "band", "names", "refused")
UT1_COLUMNS = ("category", "kind", "names", "news_like_names", "refused", "ratio_rank_news")
POOL_COLUMNS = ("assignment", "level", "code", "names", "names_news", "rule_eligible", "rule_eligible_news")
OVERLAP_KEYS = ("deal", "litigant", "optout", "owner_size", "roots", "refused", "small")

COUNTRY_NAMES = {
    "bd": "Bangladesh", "br": "Brazil", "ca": "Canada", "cn": "China", "de": "Germany",
    "es": "Spain", "fr": "France", "gb": "United Kingdom", "id": "Indonesia", "in": "India",
    "ir": "Iran", "it": "Italy", "jp": "Japan", "kr": "South Korea", "nl": "Netherlands",
    "ph": "Philippines", "pk": "Pakistan", "pl": "Poland", "ru": "Russia", "se": "Sweden",
    "tr": "Turkey", "us": "United States", "vn": "Vietnam",
}

OWNER_SIZES = (("1", "One site"), ("2-9", "Two to nine sites"), ("10+", "Ten or more sites"))
COUNTRY_HEADERS = ("Domains, ccTLD", "Domains, Wikidata", "Domains, CrUX",
                   "News-like, ccTLD", "News-like, Wikidata", "News-like, CrUX")


class SourceError(ValueError):
    """A source file lost the anchor or the shape this script reads. Fails loudly."""


# ---- reading ---------------------------------------------------------------------------

def read(rel):
    try:
        return (REPO / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise SourceError(f"{rel}: cannot be read as UTF-8 text ({type(err).__name__})") from err


def read_csv(rel, columns):
    """Data rows of a CSV file; every named column must be present and there must be rows."""
    text = read(rel)
    try:
        rows = list(csv.DictReader(io.StringIO(text, newline="")))
    except csv.Error as err:
        raise SourceError(f"{rel}: not readable as CSV ({err})") from err
    if not rows:
        raise SourceError(f"{rel}: no data rows")
    missing = [c for c in columns if c not in rows[0]]
    if missing:
        raise SourceError(f"{rel}: missing column(s) {', '.join(missing)}")
    return rows


def count(text, where):
    """A whole number from a CSV cell, thousands commas allowed."""
    try:
        return int(str(text).replace(",", ""))
    except ValueError as err:
        raise SourceError(f"{where}: {text!r} is not a whole number") from err


def number(text, where):
    try:
        return Decimal(text)
    except (InvalidOperation, TypeError) as err:
        raise SourceError(f"{where}: {text!r} is not a number") from err


# ---- formatting ------------------------------------------------------------------------

def tag(value, claim):
    return f"[{value}]{{c={claim}}}"


def lit(value):
    return f"[{value}]{{.lit}}"


def fmt(n):
    return f"{n:,}"


def half_up(value, places):
    return Decimal(value).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def share(refused, names, places):
    """Refusal rate from counts, rounded half up. Never from a rounded rate column."""
    if not names:
        raise SourceError(f"a rate with no names ({refused} refused of {names})")
    return f"{half_up(Decimal(refused) * 100 / Decimal(names), places)}%"


def half_up_ratio(value, places):
    """An exact fraction, rounded half up, as text."""
    scale = 10 ** places
    return str(Decimal(int(value * scale + Fraction(1, 2))).scaleb(-places))


# ---- news-like rates (W01, W02, W03) ---------------------------------------------------

def news_figures():
    rows = read_csv(NEWS_RATES, ("group", "band", "names", "refused"))
    cells = {}
    for r in rows:
        key = (r["group"], r["band"])
        if key in cells:
            raise SourceError(f"{NEWS_RATES}: two rows for {key}")
        cells[key] = (count(r["names"], NEWS_RATES), count(r["refused"], NEWS_RATES))

    def cell(group, band="all"):
        if (group, band) not in cells:
            raise SourceError(f"{NEWS_RATES}: no row for {group}, {band}")
        return cells[group, band]

    everyone, news, other = cell("all"), cell("news-like"), cell("other")
    if everyone[0] != 100000 or any(news[i] + other[i] != everyone[i] for i in (0, 1)):
        raise SourceError(f"{NEWS_RATES}: the news and other rows do not sum to the 100k frame")
    public = [cell(g) for g in PUBLIC_GROUPS]
    if any(refused for _, refused in public):
        raise SourceError(f"{NEWS_RATES}: a university or government group has a refusal")
    lo, hi = min(n for n, _ in public), max(n for n, _ in public)
    return {
        "news_names": news[0], "news_refused": news[1], "news_rate": share(news[1], news[0], 1),
        "other_names": other[0], "other_refused": other[1], "other_rate": share(other[1], other[0], 2),
        "refused_total": everyone[1],
        "univ_names": f"{fmt(lo)} to {fmt(hi)}", "univ_lo": lo, "univ_hi": hi, "univ_refused": 0,
        "band_1k": cell("all", "1-1k"), "band_50k": cell("all", "50k-100k"),
    }


def bands_counts():
    out = {}
    for r in read_csv(BANDS, BANDS_COLUMNS):
        if r["category"] == "(all names)" and r["kind"] == "either":
            out[r["band"]] = (count(r["names"], BANDS), count(r["refused"], BANDS))
    for key in (BAND_1K, BAND_50K):
        if key not in out:
            raise SourceError(f"{BANDS}: no all-names either row for band {key}")
    return out


def ut1_roots():
    roots = {}
    for r in read_csv(UT1, UT1_COLUMNS):
        if r["kind"] == "root":
            roots[r["category"]] = r
    for cat in ("adult", "gambling", "malware", "phishing", "redirector", "vpn", "warez"):
        if cat not in roots:
            raise SourceError(f"{UT1}: no root row for {cat}")
    return roots


def ut1_row(roots, cat):
    r = roots[cat]
    return count(r["names"], UT1), count(r["refused"], UT1)


def band_table(category, kind):
    """{band: (names, refused)} for one category and kind."""
    out = {r["band"]: (count(r["names"], BANDS), count(r["refused"], BANDS))
           for r in read_csv(BANDS, BANDS_COLUMNS) if r["category"] == category and r["kind"] == kind}
    if not out:
        raise SourceError(f"{BANDS}: no {kind} rows for {category}")
    return out


def placements(total, sizes):
    """Every way to put `total` names into bands that hold `sizes` names."""
    if not sizes:
        if total == 0:
            yield ()
        return
    for k in range(min(total, sizes[0]) + 1):
        for rest in placements(total - k, sizes[1:]):
            yield (k, *rest)


def oe(roots, cat, places=2):
    """Observed over expected refusals by rank band and news status, from the counts.

    The expected count is each name's refusal rate in its band and news status, summed. The
    committed files give a category's names per band and its news-like names in total, not its
    news-like names per band. So every placement of them is tried, and those that give the
    stored three-decimal ratio are kept. They must all print the same figure."""
    r = roots[cat]
    names, refused = ut1_row(roots, cat)
    news = count(r["news_like_names"], UT1)
    stored = Fraction(number(r["ratio_rank_news"], UT1))
    bands = band_table(cat, "root")
    if sum(n for n, _ in bands.values()) != names or sum(x for _, x in bands.values()) != refused:
        raise SourceError(f"{BANDS}: the {cat} root bands do not sum to the row of {UT1}")
    rates = {}
    for kind in ("news_like", "not_news_like"):
        table = band_table("(all names)", kind)
        if set(bands) - set(table) or any(n == 0 for n, _ in table.values()):
            raise SourceError(f"{BANDS}: the {kind} rows do not cover the bands of {cat}")
        rates[kind] = {b: Fraction(x, n) for b, (n, x) in table.items()}
    printed = set()
    for placed in placements(news, [n for n, _ in bands.values()]):
        expected = sum(k * rates["news_like"][b] + (n - k) * rates["not_news_like"][b]
                       for k, (b, (n, _)) in zip(placed, bands.items()))
        if expected and abs(refused / expected - stored) <= Fraction(1, 2000):
            printed.add(half_up_ratio(refused / expected, places))
    if len(printed) != 1:
        raise SourceError(f"{UT1}: the O/E of {cat} at {places} places does not follow from the band "
                          f"counts ({', '.join(sorted(printed)) or 'no placement gives the stored ratio'})")
    return printed.pop()


# ---- countries (W11b) ------------------------------------------------------------------

def country_floors(rule_text):
    m = re.search(r"^### 2\. Claim-eligible figures: ([\d,]+) names, or ([\d,]+) news-like names",
                  rule_text, re.M)
    if not m:
        raise SourceError(f"{RULE}: the heading of rule 2 (the floors) is gone")
    return count(m[1], RULE), count(m[2], RULE)


def country_rows():
    rows = [r for r in read_csv(POOL, POOL_COLUMNS) if r["level"] == "country"]
    if not rows:
        raise SourceError(f"{POOL}: no country rows")
    return rows


def cell_state(r, count_key, flag_key, floor):
    """'elig' when the CSV flag is TRUE; 'near' when within 10% below the floor; else 'plain'."""
    where = f"{POOL} {r['code']} {r['assignment']}"
    n, flag = count(r[count_key], where), r[flag_key]
    if flag not in ("TRUE", "FALSE"):
        raise SourceError(f"{where}: {flag_key} is {flag!r}")
    eligible = flag == "TRUE"
    if eligible != (n >= floor):
        raise SourceError(f"{where}: {flag_key} disagrees with the floor {floor} ({n})")
    if eligible:
        return "elig"
    return "near" if Decimal(floor) * Decimal("0.9") <= n else "plain"


def eligibility_counts():
    """Countries claim-eligible under each assignment, and under two or more."""
    floor_all, floor_news = country_floors(read(RULE))
    out = {"all": {}, "news": {}, "all_two_or_more": 0, "news_two_or_more": 0, "any": 0}
    per_code = {"all": {}, "news": {}}
    for r in country_rows():
        for kind, count_key, flag_key, floor in (("all", "names", "rule_eligible", floor_all),
                                                 ("news", "names_news", "rule_eligible_news", floor_news)):
            if cell_state(r, count_key, flag_key, floor) == "elig":
                out[kind][r["assignment"]] = out[kind].get(r["assignment"], 0) + 1
                per_code[kind].setdefault(r["code"], []).append(r["assignment"])
    for kind in ("all", "news"):
        out[f"{kind}_two_or_more"] = sum(1 for a in per_code[kind].values() if len(a) >= 2)
    out["any"] = len(set(per_code["all"]) | set(per_code["news"]))
    return out


def shown_countries():
    """Countries with a claim-eligible figure or a near miss, in name order, as
    (code, {assignment: row}). Each shown country needs a row under each assignment and a name."""
    floor_all, floor_news = country_floors(read(RULE))
    by = {(r["code"], r["assignment"]): r for r in country_rows()}
    shown = []
    for code in sorted({c for c, _ in by}, key=lambda c: COUNTRY_NAMES.get(c, c)):
        rows = {a: by.get((code, a)) for a in "ABC"}
        states = set()
        for r in rows.values():
            if r is not None:
                states.add(cell_state(r, "names", "rule_eligible", floor_all))
                states.add(cell_state(r, "names_news", "rule_eligible_news", floor_news))
        if not states & {"elig", "near"}:
            continue
        if code not in COUNTRY_NAMES:
            raise SourceError(f"{POOL}: no country name for code {code!r} (add it to COUNTRY_NAMES)")
        for a, r in rows.items():
            if r is None:
                raise SourceError(f"{POOL}: {code} has no row under assignment {a}, which the table needs")
        shown.append((code, rows))
    return shown


def build_countries():
    floor_all, floor_news = country_floors(read(RULE))
    counts = eligibility_counts()
    lines = [
        "| Country | " + " | ".join(COUNTRY_HEADERS) + " |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for code, rows in shown_countries():
        cells = []
        for count_key, flag_key, floor in (("names", "rule_eligible", floor_all),
                                           ("names_news", "rule_eligible_news", floor_news)):
            for a in "ABC":
                r = rows[a]
                state = cell_state(r, count_key, flag_key, floor)
                text = tag(fmt(count(r[count_key], POOL)), "W11b")
                if state == "elig":
                    text = f"**{text}**"
                elif state == "near":
                    text = f"*{text}*"
                cells.append(text)
        lines.append(f"| {COUNTRY_NAMES[code]} | " + " | ".join(cells) + " |")
    lines += [
        "",
        f"Table: Countries with a claim-eligible figure under the reporting rule, and their near misses. "
        f"A figure is claim-eligible with {tag(fmt(floor_all), 'W11b')} domains or more for all domains, "
        f"and with {tag(fmt(floor_news), 'W11b')} or more news-like domains. Bold: claim-eligible. "
        f"Italic: a near miss, within {lit('10%')} below one of those floors. The three columns of each kind "
        "use, in order, the ccTLD, the Wikidata headquarters country and the CrUX audience country. "
        "A country can carry a claim only when it is claim-eligible under at least two assignments, "
        f"which leaves {tag(counts['all_two_or_more'], 'W11')} countries for claims on all domains and "
        f"{tag(counts['news_two_or_more'], 'W11')} for news-only claims. "
        "{#tbl:countries}",
        "",
    ]
    return "\n".join(lines)


# ---- rates (Section 2) -----------------------------------------------------------------

def build_rates():
    fig = news_figures()
    bands = bands_counts()
    ut1 = ut1_roots()
    news_refused = fig["news_refused"]
    other_refused = fig["refused_total"] - news_refused
    b1k, b50k = bands[BAND_1K], bands[BAND_50K]
    if tuple(b1k) != fig["band_1k"] or tuple(b50k) != fig["band_50k"]:
        raise SourceError(f"{NEWS_RATES}: the rank band counts differ from {BANDS}")

    univ_lo = share(fig["univ_refused"], fig["univ_lo"], 1)
    univ_hi = share(fig["univ_refused"], fig["univ_hi"], 1)
    univ_rate = univ_lo if univ_lo == univ_hi else f"{univ_lo} to {univ_hi}"

    def rate_cell(cat, claim):
        names, refused = ut1_row(ut1, cat)
        return tag(share(refused, names, 1), claim)

    def oe_cell(cat, claim):
        return tag(oe(ut1, cat), claim)

    def counts_cell(cat, claim):
        names, refused = ut1_row(ut1, cat)
        return tag(fmt(names), claim), tag(fmt(refused), claim)

    rows = [
        ("News-like domains", tag(fmt(fig["news_names"]), "W01"), tag(fmt(news_refused), "W01"),
         tag(fig["news_rate"], "W01"), DASH),
        ("Other domains", tag(fmt(fig["other_names"]), "W01"), tag(fmt(other_refused), "W01"),
         tag(fig["other_rate"], "W01"), DASH),
        ("Ranks " + tag("1-1k", "W02"), tag(fmt(b1k[0]), "W02"), tag(fmt(b1k[1]), "W02"),
         tag(share(b1k[1], b1k[0], 2), "W02"), DASH),
        ("Ranks " + tag("50k-100k", "W02"), tag(fmt(b50k[0]), "W02"), tag(fmt(b50k[1]), "W02"),
         tag(share(b50k[1], b50k[0], 2), "W02"), DASH),
        ("Universities, government agencies, `.gov` and `.edu`", tag(fig["univ_names"], "W03"),
         tag(fmt(fig["univ_refused"]), "W03"), tag(univ_rate, "W03"), DASH),
        ("UT1 malware", *counts_cell("malware", "W04"), rate_cell("malware", "W04"), oe_cell("malware", "W04")),
        ("UT1 phishing", *counts_cell("phishing", "W04"), rate_cell("phishing", "W04"), oe_cell("phishing", "W04")),
        ("UT1 gambling", *counts_cell("gambling", "W05"), rate_cell("gambling", "W05"), oe_cell("gambling", "W05")),
        *((f"UT1 {label}", *counts_cell(cat, "W07"), rate_cell(cat, "W07"), oe_cell(cat, "W07"))
          for cat, label in (("redirector", "redirector"), ("vpn", "VPN"), ("warez", "warez (piracy)"))),
        ("UT1 adult", *counts_cell("adult", "W06"), rate_cell("adult", "W06"), oe_cell("adult", "W06")),
    ]
    lines = [
        "| Group | Domains | Refused | Rate | O/E |",
        # The dash counts set the column widths in print: the group labels need the room.
        "|" + "-" * 44 + "|" + "|".join("-" * 13 + ":" for _ in range(4)) + "|",
    ]
    for label, names, refused, rate, o in rows:
        lines.append(f"| {label} | {names} | {refused} | {rate} | {o} |")
    lines += [
        "",
        "Table: Refusals by group. Domains are the domains in each group, refused "
        "counts the refusals among them, and the rate is refused over domains. UT1 "
        "rows count only domains that UT1 lists themselves, not domains with only a listed subdomain or page. "
        "The UT1 lists may share domains. O/E is observed over expected "
        f"refusals by rank band and news status. {DASH}: not reported for that group. "
        "{#tbl:rates}",
        "",
    ]
    return "\n".join(lines)


# ---- overlap (L08) ---------------------------------------------------------------------

def overlap_rows():
    text = read(OVERLAP)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        raise SourceError(f"{OVERLAP}: not JSON ({err})") from err
    if not isinstance(data, dict) or not isinstance(data.get("overlap"), list):
        raise SourceError(f"{OVERLAP}: no overlap list")
    rows = data["overlap"]
    for r in rows:
        if not isinstance(r, dict) or any(k not in r for k in OVERLAP_KEYS):
            raise SourceError(f"{OVERLAP}: an overlap row lacks one of {', '.join(OVERLAP_KEYS)}")
    return rows


def overlap_cell_map(rows):
    return {(r["deal"], r["litigant"], r["optout"], r["owner_size"]): r for r in rows}


def overlap_totals():
    """Sites and refusals of deal, lawsuit groups (the cross-check against L09's 281 and 261)."""
    sites = refused = 0
    for r in overlap_rows():
        if r["deal"] == "yes" and r["litigant"]:
            sites += r["roots"]
            refused += r["refused"]
    return sites, refused


def overlap_all_totals():
    """Every overlap row, Anthropic-deal family included: the news-like total of the table."""
    rows = overlap_rows()
    return sum(r["roots"] for r in rows), sum(r["refused"] for r in rows)


def anthropic_sums():
    out = {}
    for r in overlap_rows():
        if r["deal"] == "anthropic-deal family":
            tot = out.setdefault(r["owner_size"], [0, 0])
            tot[0] += r["roots"]
            tot[1] += r["refused"]
    return out


def build_overlap():
    rows = overlap_rows()
    cells = overlap_cell_map(rows)
    anth = anthropic_sums()
    all_sites, all_refused = overlap_all_totals()
    fig = news_figures()
    yn = {True: "Yes", False: "No"}
    lines = [
        "| Deal with another developer | Lawsuit | Common Crawl opt-out | "
        + " | ".join(label for _, label in OWNER_SIZES) + " |",
        "|---|---|---|---:|---:|---:|",
    ]

    def cell(r):
        if r is None:
            return DASH
        text = tag(f"{fmt(r['refused'])} of {fmt(r['roots'])}", "L08")
        return text + (" †" if r["small"] else "")

    for deal in ("yes", "no"):
        for litigant in (False, True):
            for optout in (False, True):
                cols = [cell(cells.get((deal, litigant, optout, size))) for size, _ in OWNER_SIZES]
                lines.append(f"| {'Yes' if deal == 'yes' else 'No'} | {yn[litigant]} | {yn[optout]} | "
                             + " | ".join(cols) + " |")
    anth_cols = []
    for size, _ in OWNER_SIZES:
        if size not in anth:
            anth_cols.append(DASH)
            continue
        roots, refused = anth[size]
        text = tag(f"{fmt(refused)} of {fmt(roots)}", "L08")
        anth_cols.append(text + (" †" if roots < 10 else ""))
    lines.append("| Anthropic-deal family | any | any | " + " | ".join(anth_cols) + " |")
    lines += [
        "",
        "Table: Sites refused, by deal with another AI developer, lawsuit, Common Crawl opt-out and "
        "owner size, over the news-like sites of the full 100k deal comparison. Each cell reads refused "
        "of sites. A site counts as Yes only if a deal covers that site; No includes other sites of owners "
        "that have a deal. Opt-out is set per site. Lawsuit and owner size are set per owner. Owner size "
        "counts every domain the owner holds in the top 100k, news-like or not. "
        f"† Fewer than ten sites. {DASH}: no site in that group. The Anthropic-deal row sums its groups "
        "over lawsuit and opt-out. The table's totals are "
        f"{tag(fmt(all_sites), 'W01')} sites and {tag(fmt(all_refused), 'W01')} refusals. "
        "{#tbl:overlap}",
        "",
    ]
    return "\n".join(lines)


# ---- claim notes (for the claim rows this unit touches) --------------------------------

def claim_notes():
    """Notes for W11b and L08 (whole notes) and sentences to append to the notes of W01 to W05
    and W07. Every value in a table must appear in its claim's text or note."""
    fig = news_figures()
    bands = bands_counts()
    floor_all, floor_news = country_floors(read(RULE))
    other_refused = fig["refused_total"] - fig["news_refused"]
    b1k, b50k = bands[BAND_1K], bands[BAND_50K]
    ut1 = ut1_roots()
    univ_rate_lo = share(fig["univ_refused"], fig["univ_lo"], 1)
    univ_rate_hi = share(fig["univ_refused"], fig["univ_hi"], 1)

    countries = []
    for code, rows in shown_countries():
        vals = []
        for count_key, flag_key, floor in (("names", "rule_eligible", floor_all),
                                           ("names_news", "rule_eligible_news", floor_news)):
            for a in "ABC":
                vals.append(fmt(count(rows[a][count_key], POOL)))
        countries.append(f"{COUNTRY_NAMES[code]}: names by ccTLD {vals[0]}, Wikidata {vals[1]}, "
                         f"CrUX {vals[2]}; news-like by ccTLD {vals[3]}, Wikidata {vals[4]}, CrUX {vals[5]}.")
    w11b = (f"Floors from rule 2 of {RULE}: {fmt(floor_all)} names for an all-names figure, "
            f"{fmt(floor_news)} news-like names for a news-only figure. Countries with a claim-eligible "
            "figure or a near miss, in name order. " + " ".join(countries))

    overlap_bits = []
    cells = overlap_cell_map(overlap_rows())
    for deal in ("yes", "no"):
        for litigant in (False, True):
            for optout in (False, True):
                for size, label in OWNER_SIZES:
                    r = cells.get((deal, litigant, optout, size))
                    where = (f"deal {deal}, lawsuit {'yes' if litigant else 'no'}, "
                             f"opt-out {'yes' if optout else 'no'}, {label.lower()}")
                    if r is None:
                        overlap_bits.append(f"{where}: no sites.")
                    else:
                        overlap_bits.append(f"{where}: {fmt(r['refused'])} of {fmt(r['roots'])}.")
    anth = anthropic_sums()
    anth_bits = [f"{label.lower()} {fmt(anth[size][1])} of {fmt(anth[size][0])}"
                 for size, label in OWNER_SIZES if size in anth]
    l08 = ("Overlap rows of study/deal-comparison/full-100k/results.json: refused of sites for deal "
           "with another AI developer, lawsuit, Common Crawl opt-out and owner size. "
           + " ".join(overlap_bits)
           + " Anthropic-deal family, summed over lawsuit and opt-out: " + "; ".join(anth_bits) + ".")

    other_sentence = (f"Not news-like names: {fmt(fig['other_names'])} names, {fmt(other_refused)} refused, "
                      f"a rate of {fig['other_rate']}.")
    w02_sentence = (f"Counts for the rank rows, from {BANDS} (all names, either news status): "
                    f"{fmt(b1k[1])} of {fmt(b1k[0])} in ranks 1-1k; {fmt(b50k[1])} of {fmt(b50k[0])} "
                    "in ranks 50k-100k.")
    univ_rate = univ_rate_lo if univ_rate_lo == univ_rate_hi else f"{univ_rate_lo} to {univ_rate_hi}"
    w03_sentence = (f"{fig['univ_refused']} refused in each group, a rate of {univ_rate} "
                    "from those counts.")
    def rate_phrase(name, cat):
        names, refused = ut1_row(ut1, cat)
        return f"{name} {share(refused, names, 1)} ({fmt(refused)} of {fmt(names)})"

    w04_sentence = ("Rates from the counts: " + rate_phrase("malware", "malware") + ", "
                    + rate_phrase("phishing", "phishing") + ".")
    g_names, g_refused = ut1_row(ut1, "gambling")
    w05_sentence = (f"Gambling rate from the counts: {share(g_refused, g_names, 1)} "
                    f"({fmt(g_refused)} of {fmt(g_names)}).")
    w07_bits = []
    for cat in ("redirector", "vpn", "warez"):
        names, refused = ut1_row(ut1, cat)
        w07_bits.append(f"{cat} {fmt(refused)} of {fmt(names)} ({share(refused, names, 1)}, O/E {oe(ut1, cat)})")
    w07_sentence = f"Root rows of {UT1}: " + "; ".join(w07_bits) + "."
    return {
        "W11b": w11b,
        "L08": l08,
        "W01_append": other_sentence,
        "W02_append": w02_sentence,
        "W03_append": w03_sentence,
        "W04_append": w04_sentence,
        "W05_append": w05_sentence,
        "W07_append": w07_sentence,
    }


# ---- build -----------------------------------------------------------------------------

def build_all():
    return {"rates": build_rates(), "countries": build_countries(), "overlap": build_overlap()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="compare with the committed tables only")
    ap.add_argument("--notes", action="store_true", help="print the claim notes as JSON")
    a = ap.parse_args(argv)
    try:
        if a.notes:
            print(json.dumps(claim_notes(), indent=1, ensure_ascii=False))
            return 0
        built = build_all()
    except SourceError as err:
        print(f"FAIL  {err}", file=sys.stderr)
        return 2
    except (IndexError, KeyError, ArithmeticError) as err:
        # A row shorter than its header, or a value the arithmetic cannot take: still a source failure.
        print(f"FAIL  unreadable source row ({type(err).__name__}: {err})", file=sys.stderr)
        return 2
    status = 0
    for name, text in built.items():
        path = TABLES / f"{name}.md"
        if a.check:
            same = path.exists() and path.read_text(encoding="utf-8") == text
            print(("OK    " if same else "DIFF  ") + str(path))
            status = status or (0 if same else 1)
        else:
            TABLES.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            print(f"wrote {path}")
    return status


if __name__ == "__main__":
    sys.exit(main())
