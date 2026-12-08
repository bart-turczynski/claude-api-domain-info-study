# Pooled country refusal model

The [country reporting rule](country-rule.md)
defines the three country assignments and the comparison. Use the frozen probe's
Wikidata/Curlie news-like signal because the reference-sample comparison has yet
to select a validated publisher label. Rebuild the signal with the probe script
and the stored inputs. Use the four probe rank bands and the reporting rule's six
M49 regions, with Taiwan assigned to Asia. Assignment B maps Wikidata labels to
ISO codes before deduplicating and applying the single-country test. Keep
unassigned counts visible and exclude them from the country likelihood.

## Model

Fit each assignment separately. For each of the eight news-like by rank strata,
use the full list's refusal rate as a fixed baseline. A country's exposure
`E` is the sum of those rates over its names and its count `Y` is the sum
of their refusals. The stratified likelihood is Poisson with expected count
`E × theta`, where `theta` is the country's multiplier. The common
multiplier across strata makes the sum sufficient for fitting. This is an
indirectly standardized ratio with the same reference as the rule's unpooled
observed/expected ratio. The fit conditions on those empirical baseline rates.

Fit the Poisson log-link model with
[`mgcv::gam`](https://stat.ethz.ch/R-manual/R-devel/library/mgcv/html/random.effects.html)
using REML and one observation per occupied country-by-stratum cell. The log
exposure is an offset. Continent and country-within-continent each have
independent, zero-centered Gaussian random intercepts, with one variance
component per level estimated for each assignment. The full-list baseline
anchors the model at a multiplier of one, so there is no global intercept.
The continent multiplier is the exponential of its random intercept. The
country multiplier is the exponential of its continent and country intercepts
added together. A small country borrows from its continent, and a continent
with little information can itself shrink toward the reference.

Report the exponentiated fitted log multipliers and 95% pointwise intervals
using the Gaussian coefficient approximation on the log scale with the
smoothing-parameter uncertainty correction where available. Check convergence
and report near-zero variance components. Compare the affinity to the
continent for the five lowest exposures and the change from raw ratios for
the five highest exposures under each assignment.

## Interpretation and comparison

Show all countries with at least one assigned name. Compare the pooled
interval with 1 for a per-assignment direction. Call a direction consistent
across assignments if at least two intervals exclude 1 in the same direction
and none exclude it in the opposite direction. Compare these directions with
the country reporting rule's all-names verdicts, applying its six-continent
and country Bonferroni family, eligibility floors and agreement requirements
to these same inputs. These are exploratory pointwise intervals with no
familywise multiplicity guarantee. A country can have a pooled direction
because its continent contributes information. The original reporting rule
continues to govern the study's headline claims.

The country model estimates a common multiplier for news-like and other names.
The table also shows the rule's unpooled news-like rows where they exist.
Those rows can reflect a news-specific pattern the common country multiplier
cannot identify. Country assignments overlap and have distinct coverage and
measurement errors. The Poisson approximation and the conditional baseline
omit domain dependence, uncertainty in classification and uncertainty in the
reference rates. The results describe this snapshot.
