# The EU lift outside news (2026-12-03)

> **Final numbers pass (2026-12-05).** `eu_prep.out`, `fit_eu.out` and `eu_news.out` now cover all 100,000 names (`--blind` rebuilds the old outputs). The pre-stated test reads the same. The figures below are on the interim 99,600-name base unless they say otherwise; the paper cites the new files.

Exploratory, post hoc. The plan, `prereg-eu-2026-12-03.md`, was committed and pushed (13aa9bc)
before any fit or decomposition ran. Outputs: `eu_prep.out` (descriptive tables), `fit_eu.out`
(the test). Reference-sample names are left out of every count and fit; the section 7 model,
rebuilt from per-name rows with them included, reproduces section 7 exactly (A: EU other ×3.52
[1.97–6.28], EU news ×3.26 [1.50–7.10]; B and C likewise), as a check of the code.

## The test: press-group spillover (M0), as specified

Non-news names whose owner family (Wikidata) or label family holds a news-like name were removed
from the other-names row, with the full-list expected rates frozen.

| EU, other names | A (primary) | B | C |
|---|---|---|---|
| full (reference sample out) | ×3.33 [1.84–6.02] | ×2.77 [1.55–4.94] | ×2.85 [1.42–5.72] |
| press-family names removed | ×4.95 [2.27–10.83] | ×2.84 [1.49–5.41] | ×2.92 [1.35–6.29] |
| RR_retained / RR_full (country bootstrap, 999) | ×1.49 [1.11–2.36] | ×1.03 [0.80–1.63] | ×1.02 [0.85–1.38] |
| other-name refusals, full → retained | 188 → 141 | 126 → 107 | 154 → 132 |

- **The pre-stated M0 criterion is not met in any assignment.** The EU multiplier does not fall.
  In A it rises, and the interval of Δ (−0.398 [−0.857, −0.107]) excludes 0: the removal takes
  a larger share of the non-EU other-name refusals than of the EU ones: 23 of 75 (31%) against 24
  of 113 (21%), in the fit countries (`fit_eu.out`, line marked not in the plan). In B (EU 9 of 51,
  non-EU 10 of 75) and C (10 of 62, 12 of 92) it barely moves.
- No bootstrap draw failed or warned.

## Where the EU non-news refusals are (descriptive, `eu_prep.out`)

Assignment A: 8,277 EU non-news names, 134 refused against 51.1 expected (O/E 2.62).

- **Member states.** France (24 refused / 5.6 expected), Germany (27 / 12.7), Poland (17 / 4.1),
  Bulgaria (8 / 0.7), the Netherlands (10 / 3.3), Hungary (6 / 1.2) lead; the top three carry 55% of
  the excess (B 55%, C 78%). Leaving out any one state keeps the EU other-name multiplier between
  ×2.7 and ×3.6 (B ×2.6–3.1, C ×2.4–3.2). By the plan's rule the lift is **broad** in A and B
  and **concentrated** in C (top three above two-thirds of the excess). C's verdict rests on its
  pooled "other EU" cell having a negative excess (−8.3): against the positive excess only, the top
  three hold 24.5 of 39.8 (62%), under two-thirds, and its leave-one-out range also reads broad.
- **Site kind (Curlie).** Uninformative (the pooling of kinds with fewer than 3 refusals was not in
  the plan): 90% of EU non-news names have no Curlie entry or only
  non-English categories, and those two groups hold 130 of the 134 refusals.
- **Ledger requesters.** The Common Crawl ledger names 8 of the 134 (CEDRO 2, one each for
  six others); it cannot explain the EU lift. The matching (copied from `ledger_deals.py`) strips
  only the scheme and `www.` and keeps the first requester per name, so it may undercount a little.
- **Press family vs retained** (the refused and O/E columns were not in the plan): EU press-family
  non-news names are refused at 10–16 times their expected rate (A 27 / 1.7, B 9 / 0.9, C 12 / 1.0).

## Who owns the refused names (not in the plan)

The site-kind table says nothing, so all 150 refused EU non-news names (A, full 100k) were coded for
one question: do the site's own pages or Wikidata state a tie to a publishing or broadcasting group?
This replaces an earlier hand reading of 134 names, which rested on general knowledge. The record is
`eu-owner-record.csv`, one row per name.

| Final mark | Names | All three models agreed | Settled by the author |
|---|---|---|---|
| tied | 96 | 89 | 7 |
| no tie found | 22 | 19 | 3 |
| unresolved | 32 | 30 | 2 |
| all | 150 | 138 | 12 |

- **Marks.** Any tie counts: owned, part-owned, operated, licensed or a brand of. The ownership share
  was not assessed. `no tie found` says only that the allowed sources state none. The rubric
  (`eu-owner-rubric.md`) was written before any name was marked.
- **Sources.** Each site's own pages and Wikidata, saved on 2026-12-07 and listed in
  `eu-owner-pages.csv`. No page of the site could be read (no answer with status 200) for 42 names.
  Those rest on Wikidata or stay unresolved: 9 tied, 6 no tie found, 27 unresolved.
- **Coders.** Claude Opus 5.5, GPT-6.1-Sol through Codex and Gemini 4 Neon through Antigravity each marked
  all 150 names from the same text extracts, without seeing each other's marks. The Claude agent had
  also prepared the extracts, so it had seen some of the saved pages; the other two got only the
  extracts and the rubric.
- **A repeated run.** Gemini's first run was stopped after one batch and discarded: the prompt had
  been cut off, so eight sites never reached it and a ninth did only in part. The session that ran the coding had looked at the start
  of that batch's answers, marks included, to check their format; they were not compared with the other
  models' marks. All 150 names were then coded anew in 13 smaller batches.
- **What agreement is worth.** All three read the same extracts and can miss the same tie. The known
  limits of the extracts are in `README.md`.

### How the 12 disagreements were settled

Claude proposed each ruling and the author decided. The rules were set after the marks were seen. The
record keeps the three original marks, the final mark and the reason for each of the 12.

- **A (2 tied).** A source that lists the company's own newspapers or magazines counts as describing
  it as a publisher.
- **B (5 tied).** The site belongs to a newspaper or magazine that its operator publishes. Such
  a company is a publisher even if that title is the only one the sources show: the title counts as
  something besides its website.
- **C (2 unresolved).** Press titles are shown, but the source does not say they are the group's.
- **D (1 no tie found).** The site's own page says the ownership ended.
- **E (2 no tie found).** A company name or the word "publisher" alone is no evidence.

Rule B matters most. Codex and Gemini read the rubric more strictly for cas.sk, vogue.gr and
cotemaison.fr, and marked all three `no tie found`. With those marks the tied count would be 93, not 96.

Each site is judged on its own sources, so one company can have sites with different marks. News and
Media Holding runs cas.sk and pluska.sk, both tied, and centrum.sk, where no tie was found. Sites of
Burda companies have all three marks: esquire.de and instyle.de are tied, finanzen100.de is unresolved,
and daskochrezept.de and nebenan.de have no tie found. Of two sites of the Horyzon group, autonews.fr is
tied, since its own pages say more about the group, and positivr.fr is unresolved. The marks therefore
probably miss some ties.

For cotemaison.fr the mark rests on the site's own pages. The author later found a page of Vivendi
(https://www.vivendi.com/en/our-assets/v-collection/, read 2026-12-07) that lists Côté Maison in the
V Collection portfolio, part of Vivendi since March 2026. It supports the mark, but it is outside the
allowed sources and not the basis of the mark. No other name was looked up this way.

## Reading

- The plan said a retained multiplier near the full one means press-family assets do not account
  for the lift. **This reading departs from that, after seeing the results:** the specified test
  does not support M0, but its exposure is narrow. On the full 100k only 29 of the 150
  refused names are in a press family (`eu_prep.out`), while the owner coding ties 96 to a publishing
  or broadcasting group. So at least 67 of the 96 are outside the exposure (72 when the two lists are
  matched by name; that count is in no committed output). The two definitions differ: the exposure needs a
  family link to a news-like name, the coding takes any tie to a media group, so this is no measure of how many
  links the exposure missed. One outside it is onet.pl, run by
  Ringier Axel Springer Polska. The test therefore says little about M0 either way. Codex flagged this risk before the fit ("the retained
  population means no detected press affiliation, not verified independence").
- The owner coding fits the same batch mechanism as news, extended to
  the non-news properties of the groups that filed: the tied names include classifieds, job boards
  and portals. It cannot show that this mechanism explains the EU lift, or choose between it and an
  EU-wide legal channel: only refused names were coded, so there is no share among allowed names
  to compare with.
- Nothing here points to an EU-wide channel reaching sites of every kind (M1, M2): most refused EU
  non-news names are tied to media groups. How many of the other 54 are outside such groups is not
  known. That does not rule such channels out as the route
  by which the groups' requests reached Anthropic.

## Departures and limits

- Wikidata families above 50 names are dissolved as well as label families (the plan names only
  the label family; `owner-families.md` dissolves both). No effect here: the largest Wikidata
  family has 47 names.
- `fit_eu.R` tests "at least half" of the log effect where the plan says "more than half"; no
  effect, as Δ is negative or near 0 in every assignment.

## Next step

Code the owning group of EU and non-EU non-news names blind to refusal status (multi-level, from
company registers or Wikidata chains), then rerun this test with that exposure. The owner coding above
cannot serve as that exposure: it covers refused EU names only. A requester-level
model needs the same group coding for news names, so the two belong together.
