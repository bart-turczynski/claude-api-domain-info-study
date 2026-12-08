# Deal comparison: findings

> **Final numbers pass (2026-12-05).** The plan drops the reference sample, and the files here are that run. `full-100k/` holds the same comparison on all 100,000 names (`scripts/deal_comparison.py run --full-100k`), a departure from the plan that its README names; the paper cites it. Primary and companion read the same (primary per site 2.28, 1.60 to 2.92; per owner 1.81, 1.36 to 2.32).

The frozen comparison (`plan.md`, Amendment 1) was run once on the real outcome, by
`scripts/deal_comparison.py` at e14bf62, a commit pushed to the forge before the run.
`README.md`, `results.json` and `exposed-roots.csv` are the script's output, unedited. This note
reads them; it adds one check the plan asked for and one post hoc check the plan did not.

## Result by the frozen rule

Deal-holding owners (license or partnership with an AI company other than Anthropic, announced on
or before 2026-11-11) are refused more often than comparable news-like sites, once rank, region,
lawsuits and Common Crawl opt-outs are held fixed.

O/E per site is domain-weighted (large portfolios weigh more); per owner weighs owners equally.

- Primary (band x region x litigant x opt-out, with the ladder): 289 roots in 85 owners, 136
  refused against 57.6 expected; O/E per site 2.36 (1.64 to 3.07), per owner 1.85 (1.39 to 2.41).
  Both intervals exclude 1 on the same side with 85 owners: **associated (above 1)**.
- Companion (band x region only): 547 roots in 102 owners, 375 against 65.6; 5.72 (3.56 to 8.16)
  and 3.14 (2.37 to 4.12), associated. The two do not cover the same sites: the companion keeps
  the 258 roots the primary cannot support, so the gap is not only what lawsuits and opt-outs
  account for.

## What limits it

- **No owner that sued is in the primary.** Every litigant deal root is unsupported: all 258
  roots of the 17 deal owners that also sued (239 of them refused) sit in litigant cells with too
  few comparison families, and variant 5 (without litigants) gives the primary's exact figures.
  The primary therefore answers for deal owners with no suit, compared with sites of the same
  opt-out status, rank band and region. By roots they are mostly large chains (five owners hold
  225 of the 258; ten of the 17 have one root). The companion includes them.
- **Few owners carry it.** The tipping point is k* = 8: removing the eight owners with the largest
  positive contribution brings an interval across 1. Without the 15 largest multi-root
  contributors the primary is descriptive (per site 1.05, 0.62 to 1.67; per owner 1.46, 0.97 to
  2.10). The companion holds (k* = 22).
- **Variants agree in direction.** Every pooled variant but OpenAI-only (variant 2, 6 owners,
  descriptive) reads associated (above 1), including the
  out-of-ledger holdout (83 roots in 50 owners: 1.55 and 1.69), the named-title variant, the
  Haiku universe, the strict no-ladder strata and other-deal families out of the comparison
  group. Per-partner rows are mostly too small; Google and OpenAI read associated in both strata.
- **The frame is partly outcome-informed.** Some portfolios were first built with a fetcher that
  checks the same list, then completed with an ungated one (`../deal-frame/frame-notes.md`).
  Completion removes the outcome-dependent gaps it found; it cannot show that earlier discovery
  choices were unaffected. This is a frozen analysis of a partly outcome-informed frame, and the
  design was informed by earlier post hoc ledger results (Appendix C).
- **Association, not mechanism.** Deal-holders, litigants, opt-out requesters and large chains
  overlap (overlap table in `README.md`); the strata separate the first three only as far as cell
  support allows.

## Independent check (plan step)

Recomputed from `exposed-roots.csv` alone, outside the script: primary 289 supported roots, 85
owners, O 136, E 57.59, O/E per site 2.362, per owner 1.850; companion 547, 102, 375, 65.58,
5.718, 3.140. Identical to `results.json`.

## Post hoc: owner families without label links

Not in the plan; added after reading the real output. Family ids are named for the component's
first key, and the label-family source (`L:`, a shared brand string) joins unrelated owners into
one component: in `exposed-roots.csv`, one family named after a public broadcaster also holds an
entertainment group's and a German publisher's roots, joined through shared brand strings and a
Wikidata item. The `owner` column of `exposed-roots.csv` is therefore a link component's id, not
an owner's name. The frozen Anthropic-family exclusion also reaches through a brand string: two
country sites of a credit-data firm whose name shares that firm's initials are dropped from both
arms with the firm's family. The check below asks whether the result depends on label links.
It removes only them: the Wikidata link keeps the entertainment group and the German publisher in
one family (17 roots), so the bridge that prompted the check is not fully undone; that family is
unsupported in the primary either way, but it still shapes the companion and the per-owner
clustering. Variant 7b builds its own Wikidata-and-label families and is unchanged. Rerun with the
default families built from deal-frame, dispute-frame and Wikidata links only (`--posthoc-family-sources DCW`, output in
`posthoc-families-dcw/`):

- primary 311 roots in 88 owners, 155 against 66.0; 2.35 (1.74 to 3.02) and 1.89 (1.45 to 2.42),
  associated; k* = 10; without the 15 largest contributors, descriptive (1.16; 1.46, 1.00 to
  2.00);
- companion 547 roots in 104 owners; 5.62 and 3.12, associated;
- out-of-ledger holdout 101 roots in 51 owners; 1.72 and 1.71, associated.

The reading does not change without label links. The frozen run stays the reported one.

## Post hoc: by owner size

Not in the plan; added 2026-12-07 after an outside review of the paper. The cells do not
hold owner size, and deal sites sit mostly with large owners, which are refused more often with or without a
deal. `by_owner_size.py` (output: `by_owner_size.out`) compares the 303 deal sites of owners with no recorded
lawsuit with comparison sites of the same owner-size group, on the full 100k:

- **Owners with fewer than ten names in the 100k:** the gap holds whatever else is held (opt-out; rank band too;
  region too): O/E 2.56, 1.85 and 2.11, every interval above 1.
  Holding owners of one name and of two to nine apart (a second outside review) gives 2.31, 1.79
  and 2.18 per site and 2.29, 1.75 and 2.24 per owner, every interval above 1; with region held, 893 of 2,000
  resamples were dropped. Owners of one name alone (8 of 38 refused) are too few to tell.
- **Owners with ten or more:** inconclusive. O/E 0.95, 0.99 and 1.52 on 209, 202 and 166 of the 209 sites, with
  24 comparison owners in all. Of 2,000 resamples, 87, 421 and 1,688 were dropped for an empty cell, so the
  intervals describe only the resamples that were left, and the third is not usable. With rank band held, no
  cell reaches the plan's floor of 20 comparison owners.

The frozen reading stands as a reading of the plan's rule. It does not separate a deal from owner size for the
large owners, who hold 209 of the 303 sites.

## Paragraph for the paper

As drafted on the plan's base. `paper/draft.md` has since changed the wording and added the check by owner size:

**Deals with other AI developers: associated with refusal by the pre-set rule, among owners that
did not sue.** The comparison was frozen, with its code, before refusal was joined to the deal
frame. Sites of owners with a licensing or partnership deal with an AI developer other than
Anthropic, and no lawsuit, are refused about twice as often as comparable news-like sites of the
same rank band, region and Common Crawl opt-out status: 136 of 289 sites against 57.6 expected,
a ratio of 2.36 (1.64 to 3.07) per site, which weighs large portfolios more, and 1.85 (1.39 to
2.41) per owner, across 85 owners. All 258 news-like sites of the 17 deal owners that also sued
(239 of them refused) are left out for want of comparable sites. Holding only rank band and
region, over all 547 news-like deal sites, the ratio is 5.72 (3.56 to 8.16) per site and 3.14
(2.37 to 4.12) per owner, also associated. The result rests on few owners: without the eight
that contribute most, an interval reaches 1. Part of the frame was first built with a fetcher
that checks the same list, so this is an association in a partly outcome-informed frame, not
evidence of why the sites are listed. The overlap of deals, lawsuits, opt-outs and owner size is
tabulated in `study/deal-comparison/full-100k/README.md`.

## Unrounded companion figures (2026-12-07)

`full-100k/results.json` stores three decimals, and two companion figures fall on a rounding tie. The
run was repeated by `unrounded.py` (output: `unrounded.out`) with the same script, inputs and seeds, keeping more decimals. All 788 stored decimals
agree with the repeat. Per owner, O/E is 2.94530, so 2.95; the generated `full-100k/README.md` prints 2.94
because it rounds the stored 2.945 again. The lower bound per site is 3.31476, so 3.31.
