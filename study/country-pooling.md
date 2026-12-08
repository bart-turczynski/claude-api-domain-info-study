# Country refusal ratios with partial pooling

The [country model](country-pooling-model.md) and the [unpooled reporting
rule](country-rule.md) agree on all six all-names country directions supported
by the rule on these inputs. Germany, France, the United Kingdom and Poland
are above the full-list rate for their mix of news-like sites and rank bands.
China and Russia are below it. The ratio for the United States includes 1
under all three pooled assignments.

Another 22 countries have a direction across at least two pooled assignments.
They should be read as exploratory. The pooled intervals are pointwise and
the country model borrows information from continents. The rule uses an
eligibility floor and Bonferroni-adjusted intervals. The comparison combines
those differences.

| Country comparison | Above | Below |
| --- | --- | --- |
| Supported by both | Germany, France, United Kingdom, Poland | China, Russia |
| Direction under pooling only | Australia, Belgium, Bulgaria, Canada, Hungary, Netherlands, Spain | Bangladesh, Indonesia, Iran, Israel, Malaysia, Mexico, Norway, Pakistan, Philippines, Switzerland, Taiwan, Thailand, Turkey, Ukraine, Vietnam |
| Direction under the rule only | None | None |

For example, under assignment C France has 597 names, three below the rule's
eligibility floor. Its pooled ratio is 1.97 (95% pointwise interval 1.21–3.21).
Switzerland has zero refusals among 273 names under A and zero among 301 under B.
Both cells are below the rule's floor and both pooled intervals fall below 1.
The separate unpooled news-only verdicts are in the table. The pooled
multiplier is shared across news-like and other strata.

## Coverage and shrinkage

| Assignment | Country rows | Assigned names | Assigned refusals | Unassigned names | Unassigned refusals | Continent log SD | Country log SD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · country-code ending | 191 | 28,284 | 793 | 71,716 | 899 | 0.949 | 0.911 |
| B · Wikidata headquarters or country | 159 | 23,502 | 997 | 76,498 | 695 | 1.000 | 0.911 |
| C · single narrow CrUX audience | 228 | 46,726 | 707 | 53,274 | 985 | 0.724 | 0.866 |

The five lowest-exposure countries under each assignment are all within
0.007 ratio units of their fitted continent. Across the five highest-exposure
countries per assignment, the largest absolute change from the raw ratio is
0.065 (Russia under B, from 0.093 to 0.158 on three observed refusals). That
change is large in proportional terms even though the country stays below
the baseline. All fits converged, with the smoothing-parameter uncertainty
correction available.

[The table](country-pooling.csv) contains 578 country rows covering 234 distinct
codes, 18 continent rows and three unassigned rows. `expected` is the
full-list baseline applied to the row's mix of names. `unpooled_*` gives raw
observed/expected ratios and Byar intervals. `rule_*` gives claim
eligibility, adjusted intervals and verdicts. `rule_unadjusted_only` marks an
eligible figure with a direction at 95% and an unclear adjusted verdict. It is
blank for ineligible figures. The `_news` suffix denotes the
news-like subset. `pooled_*` gives model multipliers and intervals. A pooled
continent row gives the fitted continent effect, while its unpooled values
summarize the names assigned there.

## When all three assignments agree

Of the 100,000 domains, 7,290 have a code under all three assignments. The
three codes agree for 6,918 domains across 119 codes. Among the 6,101 domains
marked news-like by Wikidata or Curlie, 977 have all three country assignments
and 924 agree, across 88 codes. Of the 2,268 domains marked news-like by both
sources, 343 have agreeing country codes across 59 codes. The news signals are proxies for
publishers and the overlap is selective. For example, it requires a country-code
ending, so it excludes domains on generic endings even if B and C agree.

For this sensitivity check, keep only domains with the same nonempty code
under A, B and C. Within each country, divide refusals observed by the sum of
the original full-list refusal rates for the retained domains’ news-like and
rank strata. These are raw observed-to-expected ratios for one intersection.
They do not provide the separate assignments needed for a reporting-rule verdict.

| Country | All agreeing domains | Raw ratio | Agreeing news-like domains | Raw ratio |
| --- | ---: | ---: | ---: | ---: |
| Germany | 661 | 2.20× | 89 | 2.53× |
| France | 143 | 2.24× | 13 | 3.08× |
| United Kingdom | 322 | 2.38× | 38 | 2.56× |
| Poland | 220 | 1.70× | 44 | 1.27× |
| China | 205 | 0.00× | 12 | 0.00× |
| Russia | 389 | 0.00× | 35 | 0.00× |

All six raw ratios stay on the same side of 1× as the headline directions,
including in the news-like slice. China and Russia each have zero observed
refusals in these retained domains. Only Germany and Japan meet the rule’s
size floors of 600 all names or 60 news-like names in the respective
intersection. No country reaches 60 when both news signals are required.

## Post hoc: whole owners

Added 2026-12-07 after an outside review of the paper. The intervals above treat the names of
one owner as independent. `country-explain/owner_clusters.py` (output: `owner_clusters.out`) gives unpooled
ratios with intervals from resamples of whole owners, and the ratio without the two owners with the most
refusals:

- **United Kingdom:** 2.59 (1.29 to 3.53) by ending, 1.43 (0.73 to 2.15) by Wikidata, 1.90 (0.37 to 3.11) by CrUX.
  The same two newspaper chains lead under every assignment; without them 1.60, 0.88 and 0.59.
- **Poland:** Ringier Axel Springer Polska, Eurozet and Agora hold at least 18 of the 33 refused names by ending.
  Without them 1.00, 0.31 and 1.05. With the groups resampled whole, every interval includes 1. The groups come from
  the coding of refused EU names and from Wikidata, so allowed names of theirs can be missing.
- **France and Germany** stay above 1 under all three assignments.
- **China and Russia** stay below 1.
- **The EU** stays above 1 under all three assignments, for news-like and other names. Non-EU news-like names
  (0.72, 0.81, 0.92) have intervals that reach 1.

The links are much denser for owners with a deal or a lawsuit, so these intervals are not comparable across
countries: an owner that is not linked counts as many.

## Offline rebuild

Run from the checkout containing the model. Set `input_repo` to the absolute
path to a directory containing the stored `data/` tree. The probe uses the
matcher and tracked audience summary from the model checkout. Use a fresh
temporary directory so the probe rebuilds its Curlie matches from the archive.

```sh
work=$(mktemp -d)
python3 -I -B study/probe-20261113/analyze.py "$input_repo" "$work" > "$work/probe.log"
LC_ALL=en_US.UTF-8 Rscript scripts/country_pooling.R "$input_repo" \
  "$work/news_sets.json" "$work/country-pooling.csv"
cmp study/country-pooling.csv "$work/country-pooling.csv"
```

The analysis used R 4.6.2, mgcv 1.9-4 and jsonlite 2.0.0. The probe rules marked 6,101
names news-like using the stored Curlie archive and the 2026-11-14 Wikidata
facts. This is the rebuilt signal on those inputs. The original probe note
reports its earlier Wikidata snapshot.

| Input | SHA-256 |
| --- | --- |
| `data/derived/domaininfo-names.csv` | `da0a24ad5739af7da5b0b2e49efafba148410ebabacc5ebb32732d7b25924512` |
| `data/derived/crux-features.csv` | `1aad29bc21306c4d766234642a6cd9a1c3bc70f66048ac5b5643c62ed04220ee` |
| `data/derived/wikidata-facts.csv` | `10e46a40f9ba1ea242c3470db1c68b7bc77af19e21626ac5be9ed05aa6aaf3a1` |
| `data/raw/curlie-20260202/curlie-rdf-all.tar.gz` | `696098a50485445886e763c70f330a32e9214036316b0d66e67dbd54a71b0e04` |
| Rebuilt `news_sets.json` | `c8ffa9a9c05df46ab396d91745d2afc4f77049beb6575bc07e3b2f98e517787e` |

The geographical lookup is the English [UN M49 overview](https://unstats.un.org/unsd/methodology/m49/overview/)
retrieved 2026-11-20 (HTML SHA-256
`b9048114f6e7f2abda83bf03d4263c9d7cd1bd7230e3d0461025ee7839a7a1fb`).
The report counts Taiwan in Asia and retains CrUX's `xk` code in Europe
(35 names). B requires an ISO code. Its aliases cover current places whose
Wikidata labels differ from M49. Historical, ambiguous and other labels
without a current ISO code contribute no code. B falls back to P17 when
there are no P159 country labels and deduplicates mapped codes before
requiring a single country. Antarctica has no rows in these inputs.

## Checks with the stored data

These need the gitignored `data/` tree.

1. Rebuild the table as in "Offline rebuild" and compare it with `cmp`.
   The log SD columns are compared by eye with the R script's output.
2. The three-way agreement figures (7,290, 6,918 and 119 codes; 977, 924 and
   88 codes; 2,268, 343 and 59 codes; the agreement table; which countries
   meet the size floors). No tracked script produces them. To recompute them,
   take each domain's A, B and C codes from `country_assignments()` in
   `scripts/country_pooling.R` and keep domains with the same nonempty code
   under all three. Mark a domain news-like if it appears in either set of
   the rebuilt `news_sets.json` (`wdnews`, `cnews`), or in both for the
   both-sources figures. Divide each country's refusals from
   `domaininfo-names.csv` by the sum of the full-list refusal rates for the
   retained domains' news-like and rank strata. Then compare the results by
   hand with this report.
