# Dispute comparison: are AI litigants refused more often?

> **Final numbers pass (2026-12-05).** The plan drops the reference sample, and `results.json`, `exposed-roots.csv` and `a-cases.csv` here are that run. `full-100k/` holds the same comparison on all 100,000 names (`scripts/dispute_comparison.py run --reference "" --out study/dispute-comparison/full-100k`), a departure from the plan; the paper cites it. Every estimate reads the same.

2026-12-04. Plan: [plan.md](plan.md), frozen before the lawsuit frame was built (commit `f180291`), with amendment 1 (`3e1d820`) before any comparison was computed. The plan is pre-specified but not blind: aggregate refusal rates and some individual answers were known beforehand (listed in the plan). Design reviewed with Codex before freezing.

No new `domain_info` call (maintainer, 2026-12-04). Endpoint evidence: the stored Tranco top 100k run `domaininfo-tranco-PY2NJ` (2026-11-12/13). The 400 reference-sample names are dropped before anything is counted; 26 of them are frame roots and are counted nowhere.

## Short answer

**By the pre-set rule, no association: the result is descriptive.** Publishers that sued an AI company other than Anthropic are refused more than matched news publishers when each site counts once (O/E 1.71, 95% interval 1.11 to 2.55). When each owner counts once, they are refused about as often as expected (O/E 1.06, 0.32 to 1.95). The rule required both intervals to exclude 1. Every sensitivity gives the same reading. These figures include the review corrections listed under "Corrections after the first run"; the first run gave the same reading.

The gap between the two measures follows a pattern in the per-owner table: refusals come by whole portfolio. A few large US chains that sued AI companies have nearly every site refused (Gannett 36 of 37 supported sites, Advance 15 of 15, News Corp 9 of 9, McClatchy 8 of 8, Alden 7 of 7, Vox Media 5 of 5). Most litigant owners have none refused (Penske 0 of 6, Ogden 0 of 6, Perfil 0 of 4, and 19 smaller owners). The three largest owners hold 47% of the supported sites, so they drive the per-site figure. *(This reading of the per-owner table is descriptive and was not planned as a test.)*

This says nothing about who asked for a listing or why. A lawsuit is an allegation; litigants that are refused may be refused for reasons unrelated to their suits (several also hold AI licensing deals).

## Frame

Built by protocol (plan, "Exposure frame") from case trackers, court records and first-party portfolio pages, without reading any answer: [cases.csv](cases.csv) (113 cases: 23 against Anthropic, 87 against other AI developers, 2 regulatory complaints, 1 trademark-only). No suit against another AI developer by a content publisher was found filed between 2026-11-12 and 2026-12-04, so V-late is empty; four Anthropic suits fall in that window, one of which (Carlson, 2026-11-19) also names Meta and has no site in the 100k. The trademark-only case and the two regulatory complaints have no content-publisher party, so they add nothing descriptive., [parties.csv](parties.csv), [sites.csv](sites.csv) (1,417 hosts), [searches.csv](searches.csv), [frame-notes.md](frame-notes.md), hashes in [frame-freeze.json](frame-freeze.json). 200 non-Anthropic lawsuit rows were added to `../country-explain/research/deals.csv`.

Owner clusters with content-publisher parties: 75 in V only, 3 in A only, 13 in both (shown apart), 0 filed late. Content parties with no verified site list (frame notes) add no exposed site; their flagship sites are kept out of the comparison group instead ([comparison-exclusions.csv](comparison-exclusions.csv), 40 roots, 31 in the universe).

**Blindness incident (plan, amendment 1):** while building the frame, a helper's web-fetch tool refused some publisher pages, which may reflect the blocklist under study. Two of the owners involved have roots in the 100k; the estimate without both is in the table.

## Results

Universe: 5,897 news-like names (the probe's Wikidata/Curlie signal). Comparison: 5,509 roots in 5,186 owner families. Strata: deal status x rank band x country group; a stratum supports the estimate only with at least 20 comparison owner families. Intervals: bootstrap over owner families in both groups (2,000 resamples), conditional on the frame and its coding.

| Variant | Owners | Sites | Refused | Expected | O/E per site (95%) | O/E per owner (95%) | Excluded sites / owners | Top-3 owner share | Reading |
|---|---:|---:|---:|---:|---|---|---|---:|---|
| **Primary** | 31 | 142 | 90 | 52.5 | 1.71 (1.11–2.55) | 1.06 (0.32–1.95) | 122 / 6 | 0.47 | descriptive |
| No deal-holders | 21 | 57 | 16 | 5.9 | 2.71 (0.00–4.66) | 1.09 (0.00–2.34) | 6 / 2 | 0.49 | descriptive |
| License rows only | 33 | 145 | 92 | 59.4 | 1.55 (1.07–2.30) | 1.61 (0.42–2.76) | 119 / 4 | 0.47 | descriptive |
| Named parties' own sites only | 28 | 76 | 44 | 24.1 | 1.83 (1.19–2.76) | 1.97 (0.38–7.31) | 55 / 8 | 0.38 | descriptive |
| Collapse ladder | 37 | 264 | 197 | 114.5 | 1.72 (1.16–2.27) | 1.07 (0.46–1.87) | 0 / 0 | 0.56 | descriptive |
| Haiku news universe | 29 | 126 | 83 | 39.8 | 2.09 (1.29–3.49) | 1.34 (0.44–2.57) | 108 / 6 | 0.48 | descriptive |
| Country from TLD only | 33 | 184 | 124 | 68.0 | 1.82 (1.23–2.55) | 1.01 (0.42–1.79) | 80 / 4 | 0.48 | descriptive |
| Without the incident owners | 29 | 140 | 90 | 51.4 | 1.75 (1.14–2.60) | 1.13 (0.39–2.12) | 119 / 6 | 0.48 | descriptive |

Per-site rows: [exposed-roots.csv](exposed-roots.csv). Balance and all counts: [results.json](results.json). 56 litigant sites (16 owners) fall outside the news-like universe and are not estimated. Exposed owners by sector (most common party sector): news 26 owners (185 sites, 95 supported), magazine/digital media 9 (74, 45), books 2 (5, 2). Unsupported strata, with site and owner counts: `results.json`, `unsupported_strata`.

**Direct Anthropic litigants (matched cases, no estimate;** [a-cases.csv](a-cases.csv)**).** All in the 100k and the universe are owners that also sued another AI developer: Postmedia 16 of 16 sites refused, Torstar 4 of 4, Universal Music Group 0 of 1, against comparison rates of 8% to 15% in their supported strata (the strata of `nationalpost.com` and `thestar.com` have only 12 comparison families, below the support rule). Because both Canadian owners also sued OpenAI, these cases cannot separate an Anthropic suit from a suit against anyone.

## Corrections after the first run

The first run (commit `6d6d795`) gave the same reading. A review then found three departures from the plan, fixed here. They are corrections, made after the results were seen:

- **Litigants in the comparison group.** V parties with no site rows in the frame left their flagship sites in the comparison group (the plan excludes them). Their sites are now listed in `comparison-exclusions.csv` and kept out of the comparison group (never added to exposure). Expected refusals 51.1 to 52.5.
- **Owner-weighted formula.** The first run used a ratio of owner means; the plan specifies the mean of each owner's ratio. Primary per-owner O/E 1.00 (0.50 to 1.61) to 1.06 (0.32 to 1.95).
- **Incident sensitivity.** Amendment 1 named one owner; a second owner in the incident also has roots in the 100k. The sensitivity now drops both.
- Also: the bootstrap's fallback for an empty collapsed stratum now uses that level's full-sample rate (affects only the collapse ladder).

## Limits

- **Support.** 122 of 264 litigant sites in the universe sit in strata with fewer than 20 comparison families, nearly all deal-holder strata: few non-litigant news publishers hold AI deals. The primary estimate leaves them out; the collapse ladder keeps them and gives the same reading.
- **Country.** One rule for both groups (Wikidata headquarters, else country-code TLD) puts most `.com` papers without a Wikidata headquarters in "other", US and Canadian chains included. This is a weakness of the frozen rule, not corrected here.
- **Deals.** `deals.csv` is a ledger, not a census; "no deal" means none recorded.
- **Frame.** A desk census in English-language sources: sealed or non-English cases and unlisted subsidiaries can be missing. Comparison owners are "no qualifying dispute found", not "no dispute".

Reproduce: `python3 -I scripts/dispute_comparison.py run --data-dir <repo>/data`. Tests: `tests/py/test_dispute_comparison.py`.
