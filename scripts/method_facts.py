"""Figures of the paper's methods that no other result file holds.

    python3 -I scripts/method_facts.py [OUT]      default study/method-facts.csv

Reads stored data only and writes one row per figure: fact, value, source. The labelled-sample
figures come from news_correction.py and reference_sample.py, so they are what those scripts use.
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I leaves it off
import news_correction as nc  # noqa: E402
import reference_sample as rs  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = "study/reference"
CRUX = "data/derived/crux-features.csv"
HAIKU, REPEAT = "data/derived/haiku-columns.csv", "data/derived/haiku-repeat-columns.csv"
EU_RECORD, EU_PAGES = "study/country-explain/eu-owner-record.csv", "study/country-explain/eu-owner-pages.csv"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def largest_move(design, size):
    """Points by which a Section 2 share or rate moves without the names whose answer the labeller may
    have read: the share of refusals in each reporting group, and the refusal rates of news publishers
    and of other names."""
    a, b = nc.group_shares(design, "all"), nc.group_shares(design, "no_leak")
    moves = [abs(a[g][0] - b[g][0]) for g in a]
    a, b = (nc.estimate(design, size, "publisher", v)[0] for v in ("all", "no_leak"))
    return 100 * max(moves + [abs(a[q][0] - b[q][0]) for q in ("rate_h", "rate_not_h")])


def corrected(blind, fixed):
    """Second-pass rows with a changed label; a row only saved again, or with another note, does not count."""
    was = {r["name"]: r for r in blind}
    return sum(any(r[f"{k}_human2"] != was[r["name"]][f"{k}_human2"] for k in rs.COMPARED) for r in fixed)


def repeat_agreement(full, repeat, field="news_publisher_haiku"):
    """(names answered in both runs, share of them with the same label)"""
    first = {r["domain"]: r[field] for r in full if r["status_haiku"] == "ok"}
    both = [r for r in repeat if r["status_haiku"] == "ok" and r["domain"] in first]
    return len(both), sum(r[field] == first[r["domain"]] for r in both) / len(both)


def unread(record, pages):
    """Names with no page of the site read: no row of status 200, Wikidata rows aside."""
    read_ok = {p["name"] for p in pages if p["http_status"] == "200" and "wikidata.org" not in p["url"]}
    return sum(r["name"] not in read_ok for r in record)


def facts():
    design, size = nc.load()
    refused = [k for k in design if design[k]["refused"]]
    regions = nc.region_makeup(design, "all")
    out = [("confidence_level", f"{1 - nc.ALPHA:.2f}", "scripts/news_correction.py"),
           ("strata", len(design), f"{REF}/sample.csv"),
           ("refused_strata", len(refused), f"{REF}/sample.csv"),
           ("audience_group_totals", 2 * len(refused), "scripts/news_correction.py"),
           ("largest_move_points", f"{largest_move(design, size):.3f}", f"{REF}/answer-seen-in-docs.csv")]
    out += [(f"sampled_refused_{g}", sum(regions[g]["n"].values()), f"{REF}/labels-final.csv")
            for g in ("us", "eu", "broad")]
    first, blind, fixed = (read(f"{REF}/labels-{p}.csv") for p in ("first", "second-blind", "second"))
    agree = {row[0]: row for row in rs.agreement(first, blind)}
    out.append(("labelling_passes", len(rs.PASSES), "scripts/reference_sample.py"))
    for field in ("news_publisher", "audience_class"):
        out += [(f"agreement_{field}", f"{agree[field][3]:.4f}", f"{REF}/labels-second-blind.csv"),
                (f"kappa_{field}", f"{agree[field][4]:.4f}", f"{REF}/labels-second-blind.csv")]
    out.append(("second_labels_corrected", corrected(blind, fixed), f"{REF}/labels-second.csv"))
    out.append(("crux_names", sum(int(r["n_countries"] or 0) > 0 for r in read(CRUX)), CRUX))
    n, share = repeat_agreement(read(HAIKU), read(REPEAT))
    out += [("haiku_repeat_names", n, REPEAT), ("haiku_repeat_news_publisher", f"{share:.4f}", REPEAT)]
    out.append(("eu_owner_sites_unread", unread(read(EU_RECORD), read(EU_PAGES)), EU_PAGES))
    return out


def main(argv):
    out = argv[0] if argv else os.path.join(ROOT, "study", "method-facts.csv")
    rows = facts()
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["fact", "value", "source"])
        w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
