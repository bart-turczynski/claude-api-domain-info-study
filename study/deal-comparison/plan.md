# Deal comparison: plan (2026-12-05)

Committed before the analysis script exists and before the deal frame is joined to any `domain_info` answer. Changes after this commit are amendments, dated and labelled; any step added after results are read is labelled post hoc. Design reviewed before freezing by Codex and Gemini (Gemini 4 Carbon via Antigravity), 2026-12-05: both said "freeze with changes"; every change both made is taken, and the three points on which they differed were settled by a proposal both accepted (section "Design review").

## Question

Once lawsuits against AI companies and Common Crawl opt-out requests are held apart, are domains covered by a publisher's AI licensing deal or content partnership with a company other than Anthropic refused by `domain_info` more often than comparable domains without one?

This is an association. It says nothing about who asked for a listing, or why, and nothing about Anthropic's reasons. A deal is a public announcement, not a verified contract term.

## Not blind: what was known before this plan

This plan is frozen before this join, not blind to earlier outcomes on the same snapshot:
- `study/country-explain/ledger_deals.out` (post hoc, adjusted only for rank band x news-like): names in the maintainer's deal ledger licensed to non-Anthropic AI companies, 105 of 155 refused (O/E 2.68); one partner O/E 2.21, two or more 3.04; single-partner Google 0 of 5, Meta 0 of 4, OpenAI 6 of 18 (O/E 1.57).
- The same output: names in the Common Crawl opt-out ledger, 416 of 790 refused (52.7%) against 1.14% of others; news-like 58.5% against 11.6%.
- The dispute comparison (`study/dispute-comparison/`, frozen plan): litigants against non-Anthropic AI companies, per site O/E 1.71 (1.11 to 2.55), per owner 1.06 (0.32 to 1.95), descriptive under its rule; a few large chains with whole portfolios refused drive the per-site figure.
- Aggregate refusal rates by rank band, news-like status and country (probe, digest).
- The deal frame (`study/deal-frame/`, frozen, protocol first) was built blind to the list, but its first build used a list-gated fetch tool, so load failures leaked some answers to the builder (frame-notes, "Blindness"). The partly listed portfolios were then completed with curl, which the list does not gate. The builder's list of failing owners was not recorded, so no "without incident owners" sensitivity is possible; the tipping-point checks below stand in for it. Ungated completion removes outcome-dependent portfolio incompleteness; it cannot show that earlier discovery or mapping decisions were unaffected.

To isolate what was never tabulated, the **out-of-ledger holdout** (below) keeps only exposed roots that are not in the earlier deal ledger and share no owner family with it.

## Data (all pinned in `manifest.sha256` before the run)

- **Outcome:** `can_fetch` false in run `domaininfo-tranco-PY2NJ` (asked 2026-11-12/13), per registrable root, from `data/derived/domaininfo-names.csv` (checked against `data/derived/domaininfo.sha256`). No new `domain_info` call. A failure would be excluded, never counted as allowed (the run has none).
- **Reference sample:** `study/reference/sample.csv`. Owner-family exclusions are computed first; the 400 sample names are then dropped from both arms. Their count is reported, never their answers.
- **Deal frame:** `study/deal-frame/` at its frozen hashes (`frame-freeze.json`).
- **Lawsuits:** the frozen dispute frame (`study/dispute-comparison/`), owner clusters of content-publisher parties in a case against a non-Anthropic AI developer filed on or before 2026-11-11 (class V; AV clusters count as litigant).
- **Common Crawl opt-out:** `data/raw/commoncrawl-optout-20261202/ledger.csv` (hashed). A root is `optout` if the ledger lists it (host normalised as in `ledger_deals.py`: scheme, `www.` and path removed) in a notice dated on or before 2026-11-11. Later notices: reported, not used. The ledger is a published list as of 2026-12-02, not a census of requests.
- **News-like signal, ranks, countries, families:** `data/derived/wikidata-facts.csv`, `curlie-columns.csv`, `owner-families.csv`, `haiku-columns.csv` (Haiku labels are name-only: the model saw only the domain name, `study/haiku-prompt-v1.md`, so they do not depend on any fetch).

## Exposure

- A root is **exposed** if it appears in `study/deal-frame/sites.csv` under a deal with an AI company other than Anthropic, of kind `license` or `partnership`, announced on or before 2026-11-11 (year-month 2026-11 or a year-only date counts as after the cutoff unless the day is known), and it was in the owner's portfolio on 2026-11-11. Roots the frame says joined a portfolio after 2026-11-11 are not exposed through that deal.
- **Not exposed, kept in the comparison group (classified at the cutoff):** roots whose only deals are announced after 2026-11-11, and roots whose only deals are `data` kind. Sensitivity: remove them and their owner families from the comparison group. (This can move the estimate either way.)
- **Anthropic's own deals:** an owner family with any Anthropic deal row announced on or before 2026-11-11 is excluded from both arms, with all its roots; its roots are reported as descriptive cases (counts, refused, the comparison rate of each root's cell), never as an estimate.
- **Owner families** are unified across both arms by transitive closure of: the deal frame's `owner` per root, the dispute frame's owner clusters, Wikidata family and label family (`owner-families.csv`). A root with none is its own family. An exposed owner is a unified family with at least one exposed root.

## Universe and comparison group

- **Universe (primary):** roots in the Tranco 100k that are news-like by the probe's model-free signal (Wikidata P31 news or media label, or Curlie News path on a root listing; as in `scripts/dispute_comparison.py`), minus Anthropic-deal families, minus the reference sample.
- **Comparison:** universe roots that are not exposed and do not share a unified owner family with any exposed root.
- Exposed roots outside the universe are reported descriptively (by sector and refusal), not estimated.

## Strata

- **Rank band:** 1-1k, 1k-10k, 10k-50k, 50k-100k.
- **Region:** US, CA/GB/EU (EU member states, plus the United Kingdom and Canada), other with a confirmed headquarters or country-code ending, and gTLD-unmapped (no Wikidata headquarters and a generic ending). Headquarters from `wd_p159_country_label` (first value), else the country-code ending.
- **Litigant:** the root's unified owner family includes a V or AV litigant cluster.
- **Opt-out:** the root is `optout` (above).
- **Support:** a cell supports the estimate if it holds at least 20 comparison owner families.

**Ladder (primary), applied once on the observed covariate frame before any outcome is joined:**
1. Merge rank band 1-1k into 1k-10k everywhere, giving three bands: 1-10k, 10k-50k, 50k-100k. Rank bands are never merged further.
2. A cell (band x region x litigant x opt-out) below 20 comparison families takes its comparison rate from a coarser pool within the same band, litigant and opt-out status, in this order: region pairs (CA/GB/EU pooled with US; gTLD-unmapped pooled with other-confirmed), then all regions. Supported cells keep their own rate; the pooled rate is a lookup for deficient cells only.
3. Exposed roots in a cell still below 20 comparison families after step 2 are unsupported: dropped from the primary and reported (roots, owners, refused).
Litigant and opt-out status are never merged. A pooled union's support counts distinct comparison owner families across the union. Each cell's selected pool is fixed here, before resampling; the bootstrap recomputes pooled rates from the same owner draws and never reruns the ladder. The strict version, without the ladder (the original four rank bands, no pooling), is a sensitivity. The partition is unique given these rules.

## Estimates

- **Per site (domain-weighted):** O/E over supported exposed roots; E is the sum over those roots of the refusal rate among comparison roots in the root's (possibly pooled) cell. Large portfolios weigh more; said wherever the figure appears. If E is 0 the ratio is undefined and reported as such.
- **Per owner (owner-weighted):** the ratio of equal-weighted owner refusal shares, sum over owners of O_i/n_i divided by sum of E_i/n_i, where n_i is owner i's supported exposed roots. The mean of owner ratios is reported as a diagnostic only, with owners whose E_i is 0 left out and counted.
- **Uncertainty:** 95% percentile intervals by bootstrap over owners: exposed owners and comparison owner families resampled independently with replacement, whole owners with their multiplicities; support and the ladder fixed from the observed frame; comparison cell rates recomputed in each resample from the resampled comparison families; a resample in which a used cell has no comparison family takes the rate of the next pool on the ladder; a resample with E = 0 for the ratio is counted and left out, and the count reported. 2,000 resamples, seed 20261205. Intervals are conditional on the assembled frames and their coding.
- **Reading rule:** "associated" only if the per-site interval excludes 1, the per-owner interval excludes 1 on the same side, and at least 10 exposed owners are in supported cells. Otherwise descriptive, with the counts. The two-measure rule is an operational rule, not independent replication.
- **Companion estimate (beside the primary everywhere, same reading rule):** strata rank band x region only, litigant and opt-out not used. The primary answers the commissioned question (deals once suits and opt-outs are held apart); the companion answers "are deal holders refused more than comparable news publishers". If their readings differ, the paper paragraph says so and says what each means. Opt-out may be a co-symptom of the same rights stance as deals, so the primary may over-adjust; the companion may under-adjust.
- **Balance:** exposed against comparison over band, region, litigant and opt-out, in roots and owners. **Concentration:** share of supported exposed roots in the largest three owners.

## Variants (all reported; none replaces the primary)

1. By AI partner (exposed = roots with a deal with that partner; other deal holders excluded from both arms).
2. OpenAI-only holders.
3. One partner against two or more partners.
4. `license` kind only.
5. Without litigants: litigant families dropped from both arms.
6. Without opt-out roots: dropped from both arms.
7. Named-title roots only: exposed roots that enter only through group-level portfolio mapping are dropped; sensitivity on clustering: named-title roots with Wikidata or label families only, on both arms.
8. Haiku-labelled news universe (`news_publisher_haiku` yes) instead of the model-free signal.
9. Strict strata, no ladder.
10. Post-cutoff and data-kind deal roots, with their families, removed from the comparison group.
11. **Out-of-ledger holdout:** exposed roots not in the earlier deal ledger (`study/country-explain/research/deals.csv` at `d5e4a51`, the input of `ledger_deals.out`) and sharing no unified family with any of its roots.
12. **Tipping point:** k*, the smallest number of exposed owners (taken in order of their positive contribution, O_i minus E_i) whose removal brings either interval across 1; and the estimate after dropping the 15 multi-root exposed owners with the largest positive contribution. Names of reference-sample roots are never listed.

## Overlap table (descriptive)

Deal x litigant x opt-out x owner size (portfolio roots in the 100k: 1, 2-9, 10+), over the universe: roots, refused, expected (from the companion's rank band x region rates over all universe roots, since comparison-excluded cells lack a separate benchmark), O/E; cells under 10 roots flagged. Anthropic-deal roots shown as their own row.

## Procedure

1. Commit this plan (this commit).
2. Write `scripts/deal_comparison.py` and its tests; commit `manifest.sha256` of every input. Run the full pipeline end to end on a permuted outcome (`can_fetch` shuffled over the real names, fixed seed), and commit the script and that dry run before the real join.
3. Run once on the real outcome. Write `results.json`, `exposed-roots.csv` (no reference-sample root) and `README.md` with the tables, the variants, the overlap table and a paragraph the paper can use.
4. An independent check recomputes the primary per-site and per-owner point estimates from the committed tables.

## Main caveat

Comparable traffic is not a comparable media business. Within a rank band and region, deal holders are mostly commercial, rights-managed publishers; comparison roots mix those with free, nonprofit and aggregator sites, and their ownership is resolved more passively (Wikidata and labels) than the hand-built deal portfolios. Even a positive result under the rule may describe a bundle of institutional rights-management posture, not a link between third-party AI licensing and this list.

## Design review

Both reviewers (Codex, Gemini) recommended freezing with changes. Taken from both or from one without conflict: the owner-weighted estimator as a ratio of owner shares; support fixed before resampling; owner-level resampling; mapped portfolios primary with named titles as a variant; membership at the cutoff; no incident-owner list, stated, with the tipping-point checks; Anthropic-deal families excluded from both arms; transitive owner families on both arms; reference sample dropped after family exclusions; the out-of-ledger holdout; the input manifest and a permuted-outcome dry run before the real join; the "frozen before this join, not blind" wording. Settled by a proposal both accepted: the primary conditions on litigant and opt-out, with a rank x region companion beside it; the ladder above (Gemini's order; Codex accepted it and asked for the pooled-support, frozen-pool and bootstrap details now stated); post-cutoff and data-kind deal roots stay in the comparison group, with removal as a variant.

## Not in scope

robots.txt in any form (maintainer, 2026-12-04); any claim about who requested a listing or why; outreach; causal claims.

## Amendment 1 (2026-12-05, after the permuted dry run, before any real outcome is joined)

- **Degenerate intervals.** A variant with no refused exposed root has a bootstrap interval of [0, 0], which the reading rule as written would call "associated (below 1)". Such a result, or any interval of zero width, is descriptive: it is a count, not an interval. Found in the permuted dry run (`dry-run/`).
- **Implementation choices.** Where this plan is silent, `scripts/deal_comparison.py` makes the choices listed in its docstring ("Implementation choices"), fixed before the real join: date rules (a full date on or before 2026-11-11 counts; a year-month only if before 2026-11; a year only if before 2026; an empty date never; the same for deal rows, Anthropic rows and opt-out notices), litigant clusters V and AV only, family closure over every exposed frame root, any two-letter ending as a country code, the www./subdomain/parent rule for the reference sample in both arms, bootstrap seeds 20261205 (comparison families) and 20261206 (exposed owners), the holdout built from every root of the ledger at `d5e4a51` (copied as `ledger-deals-d5e4a51.csv`), sector of out-of-universe exposed roots from Haiku's site type, owner size from all of a family's names in the 100k.
- **Expected consequence, stated now:** litigant comparison families are few (21 in the dry run), and litigant status is never pooled, so most litigant exposed roots will be unsupported in the primary; they are reported, and the companion and the collapse-free variants show them.
