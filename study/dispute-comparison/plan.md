# Dispute comparison: plan (2026-12-04)

Committed before the lawsuit frame is built and before any comparison is computed. Changes after this commit are amendments, dated and labelled, and any step added after results are read is labelled post hoc.

## Question

Are publishers with a documented lawsuit against an AI company refused by `domain_info` more often than comparable publishers without one? Two exposures, kept apart in every table:

- **A, direct Anthropic dispute.** Too few owners reach the Tranco 100k (news: Torstar and Postmedia; The Globe and Mail is a reference-sample name; music publishers appear only through parent-company sites; no book publisher). A is reported as matched cases only, with no estimate.
- **V, lawsuit against another AI vendor.** The statistical comparison. It answers "are publishers that sue AI companies refused more?", not "does suing Anthropic lead to a refusal". It says nothing about who asked for a listing or why.

## Data

- **Outcome:** `can_fetch` false in run `domaininfo-tranco-PY2NJ` (asked 2026-11-12/13), per registrable root. No new `domain_info` call (maintainer, 2026-12-04). Failures would be excluded, never counted as allowed (the run has none).
- **Reference sample:** names in `study/reference/sample.csv` are dropped from both groups before anything is counted. Their count is reported, never their names' answers.

## Exposure frame

**A:** the eligible parties of a sibling project's list of Anthropic disputes (`parties.csv`, `sites.csv`, frozen there), reconciled with the Anthropic lawsuit rows of `study/country-explain/research/deals.csv`.

**V:** built after this commit, by this protocol:

- **Sources searched:** ailawsuittracker.com (every AI defendant page), the BakerHostetler and ChatGPT Is Eating the World case trackers, Wikipedia's AI copyright litigation lists, and news searches per vendor (OpenAI, Microsoft, Perplexity, Google, Meta, Stability AI, Midjourney, Cohere, xAI, Suno, Udio, and others found). Each search is logged with its date and query.
- **Case:** a lawsuit filed in a court against an AI developer over AI use of the plaintiff's content (training, output, retrieval, scraping). Each case keeps a primary evidence URL (docket, complaint, or the plaintiff's own release; a major outlet when neither exists). Trademark-only suits and regulatory complaints are recorded as separate classes (V-tm, V-reg), reported descriptively, not in the estimate.
- **Party:** a named plaintiff that is an organisation publishing content: news, magazines and digital media, reference works, books, music. Individuals, represented class members, and non-content plaintiffs are listed apart and not used.
- **Not an exposure:** criticism, opt-outs, cease-and-desist letters without a suit, and suits against Anthropic (those are A).
- **Timing:** filed on or before 2026-11-11 (the day before the answers) is V. Filed later is V-late: listed, reported descriptively, not in the estimate.
- **Domains:** the party's own content sites, verified from a first-party page (brand or portfolio page) or the pleading, mapped to registrable roots under the PSL ICANN section, each with a flag `named_party_site` (the named plaintiff's own site) or `family_site` (a sibling under the same ultimate parent). Owner cluster: the ultimate parent named on those pages, as of 2026-11-11. Exposure covers the whole owner cluster in the primary estimate; a sensitivity keeps only `named_party_site` roots. Only roots in the 100k are used. No site is visited beyond the first-party pages needed to verify ownership.
- **Owners in both A and V** are left out of the primary estimate and shown separately.
- **Ascertainment:** the search is case-based (trackers and vendor searches), so it reaches publishers regardless of their group. Comparison owners are "no qualifying dispute found under this search", not "no dispute"; a comparison owner later found to have a qualifying case is moved by amendment, with the date.
- The non-Anthropic lawsuits found are added to `deals.csv` as `kind=lawsuit` rows.

The frame is built without reading any `can_fetch` value. Outcomes are joined only by the analysis script, after the frame is frozen (hashed).

## Comparison frame and matching

- **Universe for the estimate:** roots in the 100k that are news-like by the probe's model-free signal (Wikidata P31 news or media label, or a Curlie News path on a root listing; as built in `scripts/reference_sample.py`), minus reference-sample names. Exposed roots outside the signal are reported descriptively, not estimated, so both groups come from the same frame.
- **Exposed:** universe roots whose owner cluster is a V party. **Comparison:** all other universe roots, minus roots in an A owner cluster, minus roots of a V-late party, minus roots sharing an owner family (`data/derived/owner-families.csv`, Wikidata or label family) with any A, V or V-late root.
- **Licensing deals** are a known strong correlate (names licensed to other AI vendors: 105 of 155 refused, `ledger_deals.out`). Deal status is a stratum, not an exclusion: a root is `deal` if its owner has a `license` or `partnership` row in `deals.csv` announced on or before 2026-11-11. `deals.csv` is a ledger, not a census, so "no deal" means "none recorded"; stated as a limit. Sensitivity: `license` rows only.
- **Strata:** deal status (2) x rank band (1-1k, 1k-10k, 10k-50k, 50k-100k) x country group (US, CA, GB, other). Country uses one rule for both groups: Wikidata headquarters country of the root, else country-code TLD, else "other".
- **Support:** a stratum supports the primary estimate only if it holds at least 20 comparison owner families (Wikidata or label family; a root with neither is its own family). Exposed roots in unsupported strata are excluded from the primary and reported as excluded exposure (roots, owners). Sensitivity: the collapse ladder (drop country group, then rank band; never deal status).

## Analysis

- **Primary (domain-weighted):** O/E over supported exposed roots. E is the sum over those roots of the refusal rate among comparison roots in the same stratum. Large portfolios weigh more; this is said wherever the figure appears. If E is 0 the ratio is undefined and reported as such.
- **Owner-weighted:** each exposed owner's mean observed refusal over its mean expected, averaged with equal weight per owner. Reported beside the primary, with portfolio concentration (share of exposed roots in the largest three owners).
- **Uncertainty:** 95% percentile intervals by bootstrap over owner families in both groups (exposed owners and comparison families resampled independently, comparison stratum rates recomputed each time; 2,000 resamples, seed 20261204). The intervals are conditional on the assembled frame and its coding.
- **Reading rule:** "associated" only if the domain-weighted interval excludes 1, at least 10 exposed owners are in supported strata, and the owner-weighted interval excludes 1 on the same side. Otherwise descriptive, with the counts. Passing the rule shows an association, not that litigation explains refusals or that the endpoint targets litigants.
- **Balance:** exposed vs comparison distribution over deal status, rank band and country group, in roots and owners.
- **Reported alongside:** exposed owners and roots per sector, country and deal status; unmatched and collapsed strata; V-late and non-news exposed roots; A matched cases (each A root beside comparison roots of its stratum: counts, no names of reference-sample roots).
- **Sensitivities (all reported, none replaces the primary):** deal-holders removed from both groups; `license` rows only as deal status; `named_party_site` roots only; the collapse ladder; Haiku `news_publisher_haiku` as the universe instead of the probe signal; country from country-code TLD only.

## Outcome exposure before this plan (disclosed)

This plan is pre-specified but not blind. Known before writing it: aggregate refusal rates (news-like 17.7%, by country and rank band, the probe and digest); deal-holders' rate (105 of 155); the sibling project's fresh answers for the A parties (4 of 15 publisher sites, 2026-12-03); individual answers named in earlier documents (for example `nyt.com`, `transfermarkt.*`, the copyright-services lists; one further example was removed on 2026-12-04 because it is a reference-sample name). The V frame is not yet built and its members' answers have not been read as a group.

## Main caveat

Even a positive result may pick out prominent, rights-active publishing groups whose licensing, content and visibility differ from the comparison publishers in ways the strata do not capture, and incomplete deal or lawsuit discovery can leave that pattern in place.

Design reviewed before freezing: Codex (2026-12-04) recommended freezing with six changes, all taken.

## Not in scope

Robots.txt policy (no complete, time-matched source for the universe; stated as a limit), causal claims, anything about who maintains the list.

## Amendment 1 (2026-12-04, after the frame was frozen, before any comparison was computed)

- **Blindness incident while building the frame.** A helper's web-fetch tool refused some publisher pages, and such a refusal may be the same blocklist check this study measures. Hosts affected: Yomiuri, Asahi, KBS, Folha/UOL, DPG Media, Mediahuis, NRC, Nikkei and CNN pages. The frame builder then stopped fetching those owners' pages and recorded nothing from the refusals (`frame-notes.md`). Of these owners, only Nikkei has roots in the 100k. Added sensitivity: the primary estimate without the `nikkei` owner cluster. *(Corrected after the run: CNN's owner cluster `wbd` also has roots in the 100k; the sensitivity drops both.)*
- **Implementation choices fixed before running** (the plan left them open):
  - Owner family of a comparison root: `family_wd` from `owner-families.csv` when present, else `family_label`. A comparison root is excluded if either its `family_wd` or its `family_label` equals that of any A, V or V-late root.
  - Wikidata headquarters country: `wd_p159_country_label` in `wikidata-facts.csv` (first non-empty value); else the country-code TLD (`.ca`, `.uk`, `.us`); else "other".
  - Deal cutoff: `announced` (year-month) of 2026-10 or earlier. Rows announced in 2026-11 are treated as not yet in force and counted in a note.
  - A V owner's roots are `deal` if any of its roots is listed in a deal row or shares an owner family with one.

## Corrections after the run (2026-12-04)

See the README, "Corrections after the first run". In short: V parties without site rows are kept out of the comparison group through `comparison-exclusions.csv`, and the owner-weighted O/E follows this plan's wording (mean of owner ratios).
