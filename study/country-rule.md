# Country reporting rule, version 2

Written and committed before the breakdown's first run. It decides how the allow/block breakdown shows countries, which countries can carry a country-level claim, and how such a claim is stated. The figures it rests on are from the probe (`probe-20261113.md`, section 3, and the tables `probe-20261113/geo.py` prints).

**What changed from version 1 (maintainer, 2026-11-14).** Version 1 gave a country its own row only at 600 names or more and pooled the rest by UN M49 sub-region, so a small country's figure was never shown. Version 2 shows every country on its own row, whatever its size, and adds continent rows on top. The 600-name and 60-news-like-name minimums stay, but only to fix in advance which rows can carry a claim (the family the multiple-comparison adjustment counts), not which rows are shown. A pooled model that would give small countries an estimate without any cutoff is filed separately.

## Terms

- **Assignment:** one of the probe's three ways of giving a name a country (`geo.py`):
  - **A:** the country-code ending (`cc_tld`: `uk` as `gb`; endings sold as generic, the `REPURPOSED` set, dropped);
  - **B:** the Wikidata headquarters country (`cc_wd`: P159's country, else P17; a name with two or more countries, such as `gov.il`, gets none);
  - **C:** the CrUX audience country (`cc_crux`: audience rule v1 `narrow` with exactly one country).
- **Country row:** the names one assignment gives to one country. Every country with at least one name under an assignment has a row under it.
- **Continent row:** the names one assignment gives to the countries of one continent (rule 3). Each assigned name is in exactly one country row and one continent row per assignment.
- **Claim-eligible:** said of one figure of a row, never of the row as a whole. A row's all-names figure is claim-eligible at 600 names or more; its news-only figure at 60 news-like names or more (rule 2). The two are separate: a row can be eligible for one figure and not the other. Fixed from the name counts alone, before any verdict is read.
- **Verdict:** ABOVE, BELOW or unclear, from observed/expected refusals as `geo.py` computes them (expected = the whole list's refusal rate in each news-like × rank-band stratum, applied to the row's own mix). ABOVE when the whole adjusted interval (rule 7) is above 1, BELOW when it is below 1, else unclear. Only a claim-eligible figure gets one.
- **News-only figure:** the same ratio computed on a row's news-like names alone, with the expected count from the news-like strata only. "News-like" is whatever news flag the breakdown uses: the label definitions in `labels.md` once names are labelled, the probe's rough signal before that. The table below applies the rule to the probe's signal as an illustration; the breakdown recomputes every count from the `labels.md` news flag, and cells near a threshold can then flip (see "Known consequences").

### Country codes

A and C give ISO 3166-1 alpha-2 codes (country-code endings equal ISO codes once `uk` is read as `gb`). B gives English Wikidata labels. The breakdown maps each B label to its ISO code through a fixed table written into its script, which lists every label it meets (`People's Republic of China` to `cn`, `United Kingdom` to `gb`, `South Korea` to `kr`, `Kingdom of the Netherlands` to `nl`, and so on). The order is fixed:

1. map every label of the name (P159's country labels, else P17's) to ISO codes; a label with no current ISO code (a former state, a multi-country entity) gives none;
2. deduplicate the codes;
3. apply `geo.py`'s single-country test to the codes: exactly one code gives that country, two or more give none.

So a name whose labels are Thailand and a historical Thai kingdom gets `th`, where `geo.py`, testing labels, gives it none; `gov.il` (Israel and the State of Palestine) still gets none. A name left with no code is counted on an "unassigned" line, not dropped silently. The agreement rule below compares A, B and C by ISO code.

## Rule

### 1. Every country is shown

Under each assignment, every country with at least one name gets its own row, in a table sorted by name count, with: names, refusals, refusals expected, observed/expected with its unadjusted 95% interval (Byar), and the same for its news-like names when it has any. Names with no country under an assignment are counted on that assignment's "unassigned" line. No country is pooled into another's row.

A figure that is not claim-eligible carries no verdict. Its interval is still shown and described as rule 6 says, and the table marks that figure, not the row, "not claim-eligible (n names)" for the all-names figure or "not claim-eligible (n news-like names)" for the news-only one, so a 40-name country at twice the average reads as what it is: a figure compatible, or not, with chance variation at that size, not a finding.

Why: hiding a small country loses information and costs nothing to show; Switzerland's 0 refusals among 273 `.ch` names is worth seeing even though it carries no claim. What a small row must not do is enter the multiple-comparison count (rule 7) or carry a headline sentence, and the eligibility test (rule 2) keeps it out of both.

### 2. Claim-eligible figures: 600 names, or 60 news-like names

A row is claim-eligible for an all-names verdict when it holds at least 600 names under that assignment, and for a news-only verdict when it holds at least 60 news-like names. The two tests are separate: a row can be eligible for one and not the other. They apply to country rows and continent rows alike.

Why 600: the probe's power figure. At the list's 1.7% refusal rate, a country needs roughly 600 to 900 names before a twofold difference can be told apart from chance variation at the unadjusted 95% level (probe, "Where the data runs out"). Below that, a row can almost never reach a verdict, yet every row admitted to the claim family widens every other row's adjusted interval (rule 7). With every country admitted, each assignment would compare about 165 to 230 rows (166 to 228 country codes or labels with a name in the probe) instead of about 8 to 23 (8 to 17 claim-eligible countries in the table below, plus up to six continent rows), and the adjusted bar for every row, the US and Germany included, would rise from about 2.7 to 3.1 standard errors to about 3.6 to 3.7, while the rows added could almost never reach a verdict themselves. 600 is a threshold for eligibility, not a guarantee that the row will be decisive: with the adjustment, a 600-name row with 10.2 refusals expected and 20 observed (twice the rate) is ABOVE at 95% (Byar lower bound 1.20) but unclear at the adjusted level (0.91, at z = 2.94, the quantile at m = 15, an example value of m, not any assignment's); about 900 names would be needed there, and somewhat more at m near 23 (one worked example, not a general power figure).

Why 60: the probe's figure for news-only comparisons ("Where the data runs out"). News-like names are refused at about 18% (1,075 of 6,088, probe finding 1); at that rate 60 names give an interval about 10 points either side at 95%, and about 15 points after the adjustment. Like 600, this is eligibility, not sensitivity.

### 3. Continent rows

Under each assignment, the breakdown also reports one row per continent, built from the countries' rows: the UN Statistics Division's M49 regions (Africa, Asia, Europe, Oceania), with the Americas split into M49's Northern America and Latin America and the Caribbean. That makes six continent rows. Continent rows follow rule 2 like country rows: at least 600 names for an all-names verdict, at least 60 news-like names for a news-only one.

A code M49 does not list on its own takes the region of its geography (Taiwan `tw`: Asia). Russia is in Europe and Turkey in Asia, as M49 places them.

- A continent row's verdict says nothing about its members: Europe pools Poland (above under A and C in the probe) with Ukraine (below under all three).
- Each name is in its country row and its continent row, so a continent figure and its countries' figures are not independent of each other. The adjustment (rule 7) counts continent rows in the same family as country rows anyway, to keep one interval per assignment.

Why the Americas split: the US alone holds more than half of the Americas' names under B and C, so an undivided Americas row would be mostly a second US row and hide Latin America. Why continents rather than M49 sub-regions: with every country now shown on its own, the grouped rows only need to give a coarse comparison (for instance the US against Europe or Asia), and six rows cost the adjustment less than seventeen.

### 4. No headline assignment

No assignment is singled out. Every country row, continent row and claim shows A, B and C side by side.

Why: each has a known blind spot. A misses the US (only 244 `.us` names, 2 of them news-like) and every name on a generic ending; B covers only names matched to Wikidata (29.4%); C rests on audience rule v1, which `README.md` calls weak and not final.

### 5. Agreement for a country-level claim

A country-level claim ("refused above average", "below average") needs:
- the same verdict, ABOVE or BELOW, under at least two assignments where the country's row is claim-eligible for all names (rule 2); and
- no opposite verdict under the third, if its row is claim-eligible there.

A news-only claim needs the same: the same adjusted news-only verdict under at least two assignments where the country's row is claim-eligible for news-only figures, and no opposite news-only verdict under any assignment where it is.

A continent-level claim ("Europe refused above average") follows the same two tests, with the continent's row in place of the country's. A continent verdict that fails them is shown per assignment but not stated as a claim.

Both tests use the adjusted interval (rule 7). A verdict that holds only on the unadjusted interval neither counts toward a claim nor blocks one, and a figure that is not claim-eligible neither supports nor blocks a claim. Anything else is stated as "unclear" for that country.

Why two of three: the probe already reads its tables this way (section 3). The three assignments are not independent (a `.fr` newspaper is usually France under all three), so agreement shows a result does not hinge on one assignment's quirks; it is not three independent tests, and two is a floor, not a count of tests.

### 6. How an interval is described

The top 100k is the population, not a sample (probe, "Read this first"). An interval answers "is this gap bigger than chance variation at this size?": it treats each refusal as the outcome of a process, and asks whether the row's count is out of line with what that process would give a group of this size and mix.

- An interval that includes 1 (or, for a share, the comparison share) is written "compatible with chance variation at this size".
- An interval that excludes it is written "larger than chance variation at this size would give".
- Never "margin of error", "sampling error", "confidence that the true rate is", or "not significant, so no difference".

For a figure that is not claim-eligible, only the unadjusted interval is shown, with this wording and the "not claim-eligible" mark, and never as a claim about the country.

Why: there is no sampling to have an error, and "unclear" at 300 names is a statement about size, not evidence of no difference.

### 7. Multiple comparisons: Bonferroni within each assignment, over the claim-eligible figures

Within each assignment, let m be the number of rows whose all-names figure is claim-eligible (country rows and continent rows), counted from the name counts before any verdict is read. Each such figure's verdict uses an interval at level 1 − 0.05/m: in the Byar and Wilson formulas of `geo.py`, 1.96 is replaced by the normal quantile at 1 − 0.025/m (about 2.94 at m = 15, a 99.7% interval). News-only verdicts are a separate family, with its own m: the number of rows whose news-only figure is claim-eligible, and each such figure gets its own adjusted interval at that m. A figure that is not claim-eligible is not counted in its family's m and gets no adjusted interval. The unadjusted 95% interval is shown beside the adjusted one on every claim-eligible figure; a verdict that holds only unadjusted is marked so, and neither counts toward nor blocks a claim (rule 5).

Why: each assignment compares about 8 to 23 eligible all-names figures, so one or two would look different by chance (probe, "Chance findings"). Bonferroni gives each row a fixed interval a table can show; Holm would gain a little power at the cost of an interval that depends on the row's rank. Within an assignment, not across: the three assignments test the same countries, not new ones. Counting only claim-eligible rows is what lets rule 1 show every country without widening the large countries' intervals.

## Applied to the probe's tables

An illustration on the probe's news-like signal and `geo.py`'s B labels; the breakdown recomputes every row (B through the ISO mapping above, news from `labels.md`). It covers every country `geo.py` prints under any assignment (A 42, B 27, C 31; 46 countries in all). Each cell: names (news-like names) as printed by `geo.py`. "<150" or "<300": not printed by `geo.py`; "0": the ending is dropped under A. Every country in the table, and every other country, has its own displayed row under each assignment where it has a name (rule 1); the table shows only eligibility. Claim-eligible: at least 600 names (rule 2). Country claim: possible when the country is claim-eligible under at least two assignments. News-only eligible: assignments where the row holds at least 60 news-like names; news-only claim possible when there are at least two.

| Country | Continent row | A | B | C | Claim-eligible (A · B · C) | Country claim | News-only eligible | News-only claim |
|---|---|---:|---:|---:|---|---|---|---|
| `us` United States | Northern America | 244 (2) | 7,509 (1,411) | 5,695 (734) | – · yes · yes | possible | B, C | possible |
| `ca` Canada | Northern America | 477 (34) | 494 (98) | 862 (86) | – · – · yes | no | B, C | possible |
| `ar` Argentina | Latin America and the Caribbean | 301 (27) | <150 | 422 (26) | – · – · – | no | none | no |
| `br` Brazil | Latin America and the Caribbean | 1,437 (48) | 477 (51) | 1,920 (31) | yes · – · yes | possible | none | no |
| `cl` Chile | Latin America and the Caribbean | 210 (16) | <150 | <300 | – · – · – | no | none | no |
| `co` Colombia | Latin America and the Caribbean | 0 | <150 | 328 (20) | – · – · – | no | none | no |
| `mx` Mexico | Latin America and the Caribbean | 307 (28) | 159 (37) | 467 (37) | – · – · – | no | none | no |
| `pr` Puerto Rico | Latin America and the Caribbean | <150 | <150 | 307 (12) | – · – · – | no | none | no |
| `gb` United Kingdom | Europe | 1,380 (140) | 1,439 (228) | 1,117 (108) | yes · yes · yes | possible | A, B, C | possible |
| `dk` Denmark | Europe | 161 (25) | <150 | <300 | – · – · – | no | none | no |
| `fi` Finland | Europe | 214 (42) | 156 (36) | <300 | – · – · – | no | none | no |
| `no` Norway | Europe | 157 (42) | <150 | <300 | – · – · – | no | none | no |
| `se` Sweden | Europe | 298 (57) | 269 (54) | <300 | – · – · – | no | none | no |
| `fr` France | Europe | 1,030 (142) | 992 (165) | 597 (29) | yes · yes · – | possible | A, B | possible |
| `de` Germany | Europe | 2,239 (290) | 1,419 (232) | 1,597 (130) | yes · yes · yes | possible | A, B, C | possible |
| `nl` Netherlands | Europe | 645 (95) | 392 (66) | 400 (16) | yes · – · – | no | A, B | possible |
| `be` Belgium | Europe | 232 (29) | 170 (26) | <300 | – · – · – | no | none | no |
| `at` Austria | Europe | 225 (26) | 152 (22) | <300 | – · – · – | no | none | no |
| `ch` Switzerland | Europe | 273 (31) | 300 (31) | <300 | – · – · – | no | none | no |
| `es` Spain | Europe | 549 (81) | 553 (146) | 605 (60) | – · – · yes | no | A, B, C | possible |
| `it` Italy | Europe | 901 (133) | 481 (109) | 694 (33) | yes · – · yes | possible | A, B | possible |
| `gr` Greece | Europe | 301 (35) | <150 | <300 | – · – · – | no | none | no |
| `pt` Portugal | Europe | 187 (21) | <150 | <300 | – · – · – | no | none | no |
| `pl` Poland | Europe | 766 (75) | 304 (54) | 799 (78) | yes · – · yes | possible | A, C | possible |
| `ru` Russia | Europe | 2,981 (213) | 773 (152) | 1,898 (63) | yes · yes · yes | possible | A, B, C | possible |
| `cz` Czech Republic | Europe | 406 (28) | 166 (27) | 355 (21) | – · – · – | no | none | no |
| `hu` Hungary | Europe | 248 (26) | <150 | <300 | – · – · – | no | none | no |
| `ro` Romania | Europe | 274 (35) | <150 | <300 | – · – · – | no | none | no |
| `sk` Slovakia | Europe | 161 (13) | <150 | <300 | – · – · – | no | none | no |
| `ua` Ukraine | Europe | 318 (41) | 160 (49) | 473 (47) | – · – · – | no | none | no |
| `cn` People's Republic of China | Asia | 1,272 (40) | 704 (86) | 1,279 (45) | yes · yes · yes | possible | B | no |
| `jp` Japan | Asia | 1,966 (136) | 934 (117) | 2,946 (190) | yes · yes · yes | possible | A, B, C | possible |
| `kr` South Korea | Asia | 303 (25) | 234 (54) | 830 (45) | – · – · yes | no | none | no |
| `tw` Taiwan | Asia | 340 (23) | 204 (31) | 431 (16) | – · – · – | no | none | no |
| `id` Indonesia | Asia | 394 (20) | 227 (36) | 2,001 (12) | – · – · yes | no | none | no |
| `my` Malaysia | Asia | 189 (14) | <150 | <300 | – · – · – | no | none | no |
| `ph` Philippines | Asia | 152 (8) | <150 | 542 (10) | – · – · – | no | none | no |
| `th` Thailand | Asia | <150 | <150 | 443 (11) | – · – · – | no | none | no |
| `vn` Vietnam | Asia | 304 (17) | <150 | 684 (17) | – · – · yes | no | none | no |
| `in` India | Asia | 1,348 (26) | 602 (119) | 3,123 (57) | yes · yes · yes | possible | B | no |
| `bd` Bangladesh | Asia | <150 | <150 | 583 (23) | – · – · – | no | none | no |
| `ir` Iran | Asia | 346 (24) | <150 | 551 (21) | – · – · – | no | none | no |
| `pk` Pakistan | Asia | 180 (10) | <150 | 661 (31) | – · – · yes | no | none | no |
| `tr` Turkey | Asia | 310 (38) | 257 (62) | 645 (48) | – · – · yes | no | B | no |
| `au` Australia | Oceania | 486 (39) | 349 (44) | 504 (30) | – · – · – | no | none | no |
| `za` South Africa | Africa | 270 (11) | <150 | <300 | – · – · – | no | none | no |

**Unprinted cells.** `geo.py` prints only cells with at least 150 names under A and B, and 300 under C. A rerun of `geo.py` on 2026-11-14 with those floors set to 1 (191 country codes under A, 166 Wikidata labels under B, fewer countries once mapped to ISO codes, 228 country codes under C) finds no unprinted cell with 600 names or 60 news-like names, so every country outside the table is shown but not claim-eligible under any assignment. That rerun reads the Wikidata facts as rebuilt on 2026-11-14 (the dump run), so its B counts differ slightly from the table's: India under B has 600 names (still claim-eligible, at the threshold exactly), Brazil under B 50 news-like names, Canada 496 names; no eligibility flips.

Claim-eligible all-names figures: A 11, B 8, C 17 countries. Country claims possible: 11 (the US, Brazil, Britain, France, Germany, Italy, Poland, Russia, China, Japan, India), as in version 1. Claim-eligible news-only figures: A 9, B 13, C 8. News-only claims possible: 11 (the US, Canada, Britain, France, Germany, the Netherlands, Spain, Italy, Poland, Russia, Japan), against 7 in version 1: Canada, the Netherlands, Spain and Italy gain one, because their news-like names no longer depend on the country having 600 names under the same assignment. These are the eleven countries the probe names as having about 60 news-like names under two assignments.

Where the figures come from: names and news-like names are `geo.py`'s printed columns `n` and `news n`, rerun on 2026-11-13 with the same inputs and byte-identical to the probe's run. The probe's text states the same figures for France (1,030 and 142 by ending), Spain (549, 81), Australia (486, 39), Germany (2,239, 290), Britain (1,380, 140), the US (244 and 2 by ending), Russia (2,981), China (1,272), Switzerland (273) and Norway (157, 42).

## Known consequences, accepted and not patched

- **Strong patterns without a claim.** Spain, Australia, Canada, the Netherlands and Belgium are above average in the probe under one to three assignments, but are claim-eligible for all names under at most one, so they get no all-names country claim. Their rows are shown, with intervals, marked not claim-eligible where they are. Spain, Canada and the Netherlands can still get a news-only claim. Australia has no claim-eligible row under any assignment; its figures appear on its own row and in Oceania's.
- **The below-average side too.** Turkey (below under all three in the probe) is claim-eligible under C only, so no claim; Ukraine, Iran, Switzerland, Norway and Taiwan are not claim-eligible under any assignment. All are shown.
- **A hard edge.** France has 597 names under C, three short of 600, so its C row is shown without a verdict. Its claim rests on A and B. The threshold is not moved for it; India's B row sits at exactly 600 in the 2026-11-14 rerun.
- **Counts near a threshold can flip** when the breakdown recomputes them from the `labels.md` news flag: Spain C 60 and Russia C 63 news-like names, Turkey B 62, Sweden A 57.
- **Continent verdicts mix opposite countries.** Europe pools Poland with Ukraine, and France with Switzerland. A continent verdict is never a claim about its members.
- **Small continents may get no verdict.** On the printed cells alone, Oceania is Australia (486, 349 and 504 names) and Africa is South Africa (270 under A). With the unprinted countries added, either may still fall under 600 names, or 60 news-like names, under some assignments. The breakdown settles each continent's eligibility, and so each family's m, from its pinned country-to-continent table and the name counts, before any verdict is read.
- **The US under A.** 244 `.us` names: shown, not claim-eligible; the US claim rests on B and C.

## Open for the maintainer's review

- **600 or about 900 names.** 600 is eligibility at the probe's unadjusted power figure; with the adjustment, rows of 600 to 900 names will often read "unclear" (rule 2's worked example). 900 would admit fewer, more decisive rows, at the cost of Italy's and Poland's country claims. Now that every row is shown regardless, the threshold only decides which rows can carry a claim. The rule takes 600; the same trade-off applies to 60 news-like names.
- **B's label mapping.** Mapping each country item's QID to its ISO code (Wikidata P297) instead of a label table would avoid hand-kept labels; not adopted in this version.
