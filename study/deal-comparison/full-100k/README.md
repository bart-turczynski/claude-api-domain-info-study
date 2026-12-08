# Deal comparison: results

Outcome: **real, FULL 100k (reference sample kept; the frozen plan drops it)**. Run `domaininfo-tranco-PY2NJ`, cutoff 2026-11-11, 2000 resamples, seed 20261205. Plan: `plan.md`; script: `scripts/deal_comparison.py`; every figure below is read from `results.json`.

## Primary and companion

Per site is domain-weighted: large portfolios weigh more.

| estimate | roots | owners | O | E | O/E per site (95%) | O/E per owner (95%) | reading |
|---|---|---|---|---|---|---|---|
| primary (band x region x litigant x opt-out, ladder) | 303 | 88 | 144 | 63.2 | 2.28 (1.60 to 2.92) | 1.81 (1.36 to 2.32) | associated (above 1) |
| companion (band x region, ladder) | 584 | 106 | 405 | 75.6 | 5.36 (3.31 to 7.56) | 2.94 (2.25 to 3.80) | associated (above 1) |

- primary: 584 exposed roots in 106 owners; unsupported 281 roots (18 owners, 261 refused); pools used (roots by ladder level 0/1/2): 268/11/24; comparison 5322 roots in 4951 families; top-3 owner share 0.37; owner-ratio mean (diagnostic) 1.32, 0 owners with E = 0 left out; resamples left out: 0 (E = 0, per site), 0 (per owner), 0 (no pool).
- companion: 584 exposed roots in 106 owners; unsupported 0 roots (0 owners, 0 refused); pools used (roots by ladder level 0/1/2): 584/0/0; comparison 5322 roots in 4951 families; top-3 owner share 0.37; owner-ratio mean (diagnostic) 2.97, 0 owners with E = 0 left out; resamples left out: 0 (E = 0, per site), 0 (per owner), 0 (no pool).

## Tipping point

- primary: k* = 7; without the 15 multi-root owners with the largest positive contribution: O/E per site 1.06 (0.63 to 1.62), per owner 1.47 (0.98 to 2.00), descriptive.
- companion: k* = 22; without the 15 multi-root owners with the largest positive contribution: O/E per site 2.09 (1.39 to 2.98), per owner 2.47 (1.83 to 3.25), associated (above 1).

## Variants

Each row: primary strata, then companion strata.

| estimate | roots | owners | O | E | O/E per site (95%) | O/E per owner (95%) | reading |
|---|---|---|---|---|---|---|---|
| 1 partner Amazon | 78 | 4 | 57 | 16.9 | 3.37 (0.00 to 4.35) | 1.65 (0.00 to 3.95) | descriptive |
| 1 partner Amazon (companion) | 133 | 10 | 111 | 18.5 | 6.00 (3.73 to 9.96) | 6.44 (3.56 to 13.81) | associated (above 1) |
| 1 partner Apple | 1 | 1 | 0 | 0.0 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Apple (companion) | 1 | 1 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Google | 51 | 19 | 35 | 9.9 | 3.52 (1.64 to 4.20) | 2.54 (1.46 to 3.83) | associated (above 1) |
| 1 partner Google (companion) | 55 | 23 | 37 | 11.4 | 3.24 (2.11 to 3.81) | 2.94 (2.04 to 4.09) | associated (above 1) |
| 1 partner KDDI | 5 | 4 | 3 | 0.6 | 4.92 (0.00 to 7.22) | 4.62 (0.00 to 7.06) | descriptive |
| 1 partner KDDI (companion) | 5 | 4 | 3 | 0.6 | 5.06 (0.00 to 7.42) | 4.74 (0.00 to 7.28) | descriptive |
| 1 partner LG AI Research | 1 | 1 | 0 | 0.0 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner LG AI Research (companion) | 1 | 1 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Meta | 34 | 8 | 29 | 11.4 | 2.54 (0.88 to 3.29) | 1.90 (1.00 to 2.85) | descriptive |
| 1 partner Meta (companion) | 57 | 11 | 51 | 7.8 | 6.50 (3.23 to 10.03) | 3.89 (2.24 to 7.35) | associated (above 1) |
| 1 partner Microsoft | 45 | 4 | 44 | 13.2 | 3.33 (2.37 to 6.14) | 3.39 (1.78 to 5.74) | descriptive |
| 1 partner Microsoft (companion) | 233 | 9 | 226 | 25.7 | 8.81 (5.70 to 11.22) | 5.57 (3.56 to 9.25) | descriptive |
| 1 partner Mistral | 1 | 1 | 1 | 0.3 | 3.09 (2.53 to 3.98) | 3.09 (2.53 to 3.98) | descriptive |
| 1 partner Mistral (companion) | 1 | 1 | 1 | 0.4 | 2.64 (2.24 to 3.22) | 2.64 (2.24 to 3.22) | descriptive |
| 1 partner Moonshot AI | 2 | 1 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Moonshot AI (companion) | 2 | 1 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner NVIDIA | 1 | 1 | 0 | 0.0 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner NVIDIA (companion) | 1 | 1 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner OpenAI | 117 | 16 | 61 | 25.9 | 2.35 (1.37 to 3.23) | 2.46 (1.55 to 3.50) | associated (above 1) |
| 1 partner OpenAI (companion) | 207 | 23 | 142 | 26.0 | 5.46 (3.10 to 7.92) | 4.15 (3.02 to 6.10) | associated (above 1) |
| 1 partner OpenEvidence | 2 | 2 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner OpenEvidence (companion) | 2 | 2 | 0 | 0.2 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Particle | 5 | 5 | 2 | 0.6 | 3.12 (0.00 to 4.26) | 3.12 (0.00 to 4.26) | descriptive |
| 1 partner Particle (companion) | 7 | 7 | 4 | 1.0 | 4.15 (1.84 to 12.80) | 4.15 (1.84 to 12.80) | descriptive |
| 1 partner Perplexity | 62 | 18 | 24 | 10.6 | 2.27 (1.27 to 2.79) | 1.58 (0.89 to 2.46) | descriptive |
| 1 partner Perplexity (companion) | 215 | 24 | 173 | 20.3 | 8.50 (2.58 to 13.99) | 3.10 (1.94 to 4.67) | associated (above 1) |
| 1 partner ProRata | 119 | 32 | 43 | 19.0 | 2.26 (0.43 to 3.42) | 0.73 (0.19 to 1.38) | descriptive |
| 1 partner ProRata (companion) | 188 | 42 | 106 | 27.3 | 3.88 (2.28 to 6.56) | 2.45 (1.39 to 3.93) | associated (above 1) |
| 1 partner Qwant | 26 | 8 | 23 | 12.8 | 1.79 (1.42 to 2.54) | 1.86 (1.42 to 2.54) | descriptive |
| 1 partner Qwant (companion) | 26 | 8 | 23 | 7.4 | 3.12 (2.39 to 3.75) | 2.85 (2.38 to 3.43) | descriptive |
| 1 partner Reka AI | 1 | 1 | 0 | 0.0 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Reka AI (companion) | 1 | 1 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Snowflake | 16 | 2 | 15 | 6.0 | 2.51 (0.00 to 3.60) | 1.19 (0.00 to 3.34) | descriptive |
| 1 partner Snowflake (companion) | 119 | 3 | 116 | 7.2 | 16.21 (0.00 to 23.53) | 9.16 (0.00 to 19.48) | descriptive |
| 1 partner SoftBank | 1 | 1 | 0 | 0.0 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner SoftBank (companion) | 1 | 1 | 0 | 0.0 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Synthesia | 1 | 1 | 0 | 0.0 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Synthesia (companion) | 1 | 1 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Uzabase | 2 | 2 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner Uzabase (companion) | 2 | 2 | 0 | 0.1 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner You.com | 1 | 1 | 0 | 0.2 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 1 partner You.com (companion) | 1 | 1 | 0 | 0.3 | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.00) | descriptive |
| 2_openai_only | 41 | 6 | 6 | 4.4 | 1.35 (0.35 to 4.12) | 2.86 (1.68 to 4.32) | descriptive |
| 2_openai_only (companion) | 48 | 7 | 6 | 5.5 | 1.09 (0.22 to 3.59) | 2.56 (1.40 to 3.81) | descriptive |
| 3_one_partner | 148 | 66 | 48 | 30.6 | 1.57 (1.11 to 2.20) | 1.69 (1.22 to 2.28) | associated (above 1) |
| 3_one_partner (companion) | 240 | 76 | 126 | 37.2 | 3.38 (2.12 to 5.29) | 2.52 (1.88 to 3.27) | associated (above 1) |
| 3_two_or_more_partners | 155 | 25 | 96 | 32.6 | 2.94 (2.11 to 3.65) | 2.03 (1.38 to 2.86) | associated (above 1) |
| 3_two_or_more_partners (companion) | 344 | 36 | 279 | 38.3 | 7.28 (4.15 to 11.68) | 3.88 (2.79 to 5.54) | associated (above 1) |
| 4_license_only | 258 | 70 | 117 | 48.9 | 2.39 (1.53 to 3.10) | 1.73 (1.23 to 2.34) | associated (above 1) |
| 4_license_only (companion) | 533 | 86 | 373 | 65.0 | 5.74 (3.56 to 8.07) | 3.02 (2.21 to 3.95) | associated (above 1) |
| 5_without_litigants | 303 | 88 | 144 | 63.2 | 2.28 (1.58 to 2.93) | 1.81 (1.37 to 2.29) | associated (above 1) |
| 5_without_litigants (companion) | 303 | 88 | 144 | 39.7 | 3.63 (2.38 to 5.06) | 2.58 (2.02 to 3.20) | associated (above 1) |
| 6_without_optout | 202 | 71 | 72 | 23.0 | 3.12 (1.87 to 4.03) | 2.67 (2.02 to 3.39) | associated (above 1) |
| 6_without_optout (companion) | 293 | 81 | 145 | 40.3 | 3.60 (2.49 to 4.66) | 2.79 (2.08 to 3.65) | associated (above 1) |
| 7_named_title | 97 | 68 | 43 | 24.6 | 1.75 (1.29 to 2.32) | 1.72 (1.24 to 2.27) | associated (above 1) |
| 7_named_title (companion) | 116 | 82 | 58 | 19.6 | 2.96 (2.32 to 3.80) | 2.77 (2.08 to 3.68) | associated (above 1) |
| 7_named_title_wd_label_families | 106 | 100 | 49 | 27.1 | 1.81 (1.41 to 2.27) | 1.78 (1.39 to 2.23) | associated (above 1) |
| 7_named_title_wd_label_families (companion) | 117 | 111 | 59 | 22.0 | 2.68 (2.21 to 3.21) | 2.64 (2.18 to 3.18) | associated (above 1) |
| 8_haiku_universe | 262 | 81 | 108 | 49.5 | 2.18 (1.39 to 3.04) | 1.81 (1.34 to 2.35) | associated (above 1) |
| 8_haiku_universe (companion) | 491 | 98 | 325 | 61.9 | 5.25 (3.10 to 7.75) | 2.95 (2.20 to 3.91) | associated (above 1) |
| 9_strict_no_ladder | 257 | 76 | 117 | 44.8 | 2.61 (1.85 to 3.45) | 2.10 (1.65 to 2.67) | associated (above 1) |
| 9_strict_no_ladder (companion) | 553 | 93 | 382 | 69.2 | 5.52 (3.29 to 7.71) | 2.83 (2.14 to 3.67) | associated (above 1) |
| 10_other_deal_families_out_of_comparison | 303 | 88 | 144 | 61.4 | 2.35 (1.62 to 3.02) | 1.85 (1.41 to 2.38) | associated (above 1) |
| 10_other_deal_families_out_of_comparison (companion) | 584 | 106 | 405 | 72.1 | 5.62 (3.53 to 7.89) | 3.04 (2.38 to 3.94) | associated (above 1) |
| 11_out_of_ledger_holdout | 89 | 53 | 33 | 21.6 | 1.52 (1.05 to 2.04) | 1.70 (1.18 to 2.30) | associated (above 1) |
| 11_out_of_ledger_holdout (companion) | 91 | 55 | 34 | 13.7 | 2.49 (1.68 to 3.26) | 2.37 (1.73 to 3.07) | associated (above 1) |

## Balance (exposed against comparison; roots and owners)

**band4**

| value | exposed roots | exposed owners | comparison roots | comparison families |
|---|---|---|---|---|
| 1-1k | 31 | 26 | 32 | 31 |
| 10k-50k | 280 | 47 | 2651 | 2523 |
| 1k-10k | 141 | 60 | 675 | 627 |
| 50k-100k | 132 | 21 | 1964 | 1939 |

**region**

| value | exposed roots | exposed owners | comparison roots | comparison families |
|---|---|---|---|---|
| CA/GB/EU | 159 | 35 | 1480 | 1374 |
| US | 109 | 37 | 673 | 655 |
| gTLD-unmapped | 268 | 45 | 1724 | 1686 |
| other | 48 | 24 | 1445 | 1345 |

**lit**

| value | exposed roots | exposed owners | comparison roots | comparison families |
|---|---|---|---|---|
| False | 303 | 88 | 5246 | 4930 |
| True | 281 | 18 | 76 | 21 |

**opt**

| value | exposed roots | exposed owners | comparison roots | comparison families |
|---|---|---|---|---|
| False | 293 | 81 | 5000 | 4659 |
| True | 291 | 37 | 322 | 307 |

## Overlap table (descriptive)

Expected from three-band x region rates over all universe roots; `small` marks cells under 10 roots.

| deal | litigant | opt-out | owner size | roots | O | E | O/E | small |
|---|---|---|---|---|---|---|---|---|
| anthropic-deal family | False | False | 2-9 | 2 | 0 | 0.4 | 0.00 | yes |
| anthropic-deal family | False | True | 1 | 1 | 1 | 0.2 | 4.22 | yes |
| anthropic-deal family | True | False | 10+ | 7 | 2 | 2.5 | 0.81 | yes |
| anthropic-deal family | True | True | 10+ | 1 | 1 | 0.5 | 2.09 | yes |
| no | False | False | 1 | 4020 | 316 | 654.1 | 0.48 |  |
| no | False | False | 10+ | 91 | 33 | 22.7 | 1.46 |  |
| no | False | False | 2-9 | 872 | 140 | 165.8 | 0.84 |  |
| no | False | True | 1 | 257 | 76 | 49.6 | 1.53 |  |
| no | False | True | 10+ | 13 | 11 | 4.8 | 2.30 |  |
| no | False | True | 2-9 | 50 | 14 | 12.6 | 1.11 |  |
| no | True | False | 1 | 7 | 0 | 0.9 | 0.00 | yes |
| no | True | False | 10+ | 133 | 45 | 24.3 | 1.85 |  |
| no | True | False | 2-9 | 22 | 0 | 4.0 | 0.00 |  |
| no | True | True | 1 | 1 | 0 | 0.2 | 0.00 | yes |
| no | True | True | 10+ | 35 | 27 | 7.2 | 3.75 |  |
| no | True | True | 2-9 | 5 | 5 | 1.0 | 5.24 | yes |
| yes | False | False | 1 | 35 | 8 | 8.2 | 0.97 |  |
| yes | False | False | 10+ | 133 | 47 | 28.4 | 1.65 |  |
| yes | False | False | 2-9 | 34 | 17 | 7.9 | 2.16 |  |
| yes | False | True | 1 | 3 | 0 | 0.5 | 0.00 | yes |
| yes | False | True | 10+ | 76 | 62 | 18.0 | 3.45 |  |
| yes | False | True | 2-9 | 22 | 10 | 6.3 | 1.59 |  |
| yes | True | False | 1 | 2 | 1 | 0.5 | 2.11 | yes |
| yes | True | False | 10+ | 89 | 72 | 23.4 | 3.08 |  |
| yes | True | True | 1 | 3 | 3 | 1.0 | 3.15 | yes |
| yes | True | True | 10+ | 180 | 178 | 29.3 | 6.08 |  |
| yes | True | True | 2-9 | 7 | 7 | 1.4 | 5.04 | yes |

## Anthropic-deal families (descriptive, no estimate)

25 families, 56 roots in the 100k (5 with can_fetch false); news-like 11 roots (4 with can_fetch false); 0 reference-sample roots withheld; 2 reference-sample roots counted but not listed. Each root beside the comparison rate of its cell (no sum, no O/E):

| family | root | rank | news-like | can_fetch false | primary cell rate | companion cell rate |
|---|---|---|---|---|---|---|
| D:McGraw Hill | achieve3000.com | 48820 | no | no | unsupported | 0.06 |
| D:McGraw Hill | aleks.com | 21012 | no | no | unsupported | 0.06 |
| D:Associated Press | apnews.com | 780 | yes | yes | 0.41 | 0.11 |
| D:Springer Nature | apress.com | 83003 | no | no | unsupported | 0.04 |
| D:Springer Nature | biomedcentral.com | 1424 | no | no | unsupported | 0.38 |
| D:Springer Nature | digital-science.com | 44991 | no | no | unsupported | 0.28 |
| D:Dun & Bradstreet | dnb.com | 6298 | no | no | 0.32 | 0.38 |
| D:Dun & Bradstreet | dnb.de | 24362 | no | no | 0.24 | 0.28 |
| D:Dun & Bradstreet | dnb.nl | 38322 | no | no | 0.24 | 0.28 |
| D:Dun & Bradstreet | dnb.no | 16889 | no | no | 0.05 | 0.05 |
| D:John Wiley & Sons | dummies.com | 15966 | yes | no | 0.04 | 0.06 |
| D:Experian | experian.co.uk | 29672 | no | no | 0.24 | 0.28 |
| D:Experian | experian.com | 5301 | no | no | 0.32 | 0.38 |
| D:Experian | experian.in | 79708 | no | no | 0.04 | 0.04 |
| D:FactSet | factset.com | 16133 | no | no | 0.03 | 0.03 |
| D:Financial Modeling Prep | financialmodelingprep.com | 37497 | no | no | 0.04 | 0.06 |
| D:Springer Nature | fischerverlage.de | 74516 | no | no | unsupported | 0.16 |
| D:IBISWorld | ibisworld.com | 11861 | no | no | 0.04 | 0.06 |
| D:LSEG | lseg.com | 19363 | no | no | 0.24 | 0.28 |
| D:Springer Nature | macmillan.com | 13442 | no | no | unsupported | 0.06 |
| D:Springer Nature | macmillan.org.uk | 27065 | no | no | unsupported | 0.28 |
| D:Springer Nature | macmillanlearning.com | 20652 | no | no | unsupported | 0.03 |
| D:McGraw Hill | mheducation.com | 2905 | no | no | unsupported | 0.06 |
| D:McGraw Hill | mhmedical.com | 39527 | no | no | unsupported | 0.06 |
| D:Moody's | moodys.cloud | 58216 | no | no | 0.04 | 0.06 |
| D:Moody's | moodys.com | 11494 | no | no | 0.03 | 0.03 |
| D:Moody's | moodysanalytics.com | 55172 | no | no | 0.04 | 0.04 |
| D:Morningstar | morningstar.com | 3622 | no | no | 0.03 | 0.06 |
| D:MSCI | msci.com | 16505 | no | no | 0.03 | 0.03 |
| D:Springer Nature | nature.com | 294 | yes | no | unsupported | 0.38 |
| D:Springer Nature | nature.org | 11136 | no | no | unsupported | 0.03 |
| D:Springer Nature | palgrave.com | 26045 | no | no | unsupported | 0.28 |
| D:Springer Nature | panmacmillan.com | 55965 | no | no | unsupported | 0.06 |
| D:Morningstar | pitchbook.com | 10944 | no | no | 0.03 | 0.03 |
| D:The Globe and Mail Inc. | reuters.co.uk | 85585 | no | yes | unsupported | 0.16 |
| D:The Globe and Mail Inc. | reuters.tv | 59172 | no | no | unsupported | 0.04 |
| D:The Globe and Mail Inc. | reutersmedia.net | 12789 | no | no | unsupported | 0.06 |
| D:Springer Nature | rowohlt.de | 79576 | no | no | unsupported | 0.16 |
| D:Springer Nature | scientificamerican.com | 1998 | yes | no | unsupported | 0.06 |
| D:S&P Global | spglobal.com | 3420 | no | no | 0.09 | 0.11 |
| D:Springer Nature | springer.com | 309 | yes | no | unsupported | 0.38 |
| D:Springer Nature | springer.de | 63063 | yes | no | unsupported | 0.16 |
| D:Springer Nature | springernature.com | 6334 | no | no | unsupported | 0.06 |
| D:Springer Nature | springernature.io | 23339 | no | no | unsupported | 0.05 |
| D:Third Bridge | thirdbridge.com | 63124 | no | no | 0.04 | 0.06 |
| D:The Globe and Mail Inc. | thomsonreuters.co.uk | 6135 | no | no | unsupported | 0.38 |
| D:The Globe and Mail Inc. | thomsonreuters.com | 2603 | no | no | unsupported | 0.38 |
| D:The Globe and Mail Inc. | thomsonreuters.net | 6130 | no | no | unsupported | 0.11 |
| D:The Globe and Mail Inc. | thomsonreuters.org | 12549 | no | no | unsupported | 0.06 |
| D:Verisk | verisk.com | 27416 | no | no | 0.03 | 0.03 |
| D:The Globe and Mail Inc. | westlaw.com | 13144 | yes | yes | unsupported | 0.06 |
| D:John Wiley & Sons | wiley.com | 318 | yes | no | 0.03 | 0.06 |
| D:Springer Nature | zeit.de | 2437 | yes | yes | unsupported | 0.38 |
| D:John Wiley & Sons | zybooks.com | 47119 | no | no | 0.04 | 0.06 |

## Exposed roots outside the universe (descriptive)

| sector (Haiku, name-only) | roots | owners | O |
|---|---|---|---|
| commerce | 14 | 5 | 1 |
| community | 9 | 4 | 6 |
| corporate | 2 | 2 | 1 |
| editorial | 82 | 28 | 35 |
| education_research | 1 | 1 | 0 |
| entertainment | 6 | 2 | 1 |
| online_service | 3 | 3 | 0 |
| reference | 6 | 5 | 1 |
| unknown | 13 | 8 | 6 |

Exposed frame roots not in the 100k: 715.

## Notes

- Universe (news-like, model-free): 6101 roots in the 100k before the Anthropic-family and reference-sample exclusions, 6090 after; Haiku universe 6183 before exclusions.
- Reference-sample names dropped after the family exclusions: 0 from the exposed arm, 0 from the comparison arm (0 in the news-like universe). Never listed.
- Opt-out roots in the 100k (notice on or before the cutoff): 834; only in later or undated notices: 3 (not used).
- Frame: 1443 exposed roots, 146 other deal roots (later, undated or data-kind only), 31 Anthropic-deal roots.

## Paragraph for the paper

TODO: written after the real run, from the tables above.
