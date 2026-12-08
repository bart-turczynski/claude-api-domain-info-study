# Claims against their evidence

Written by `python3 -I scripts/claims_map.py > paper/claims-map-report.md`; do not edit by hand. The map is `paper/claims-map.csv`; the script's header explains it.

Numbers are read as digits and as these words: "two" to "twenty", "half", "third", "quarter", "tenth" and "single"; "zero", "one" and "none" only when tagged.

- Claims: 97, of which 1 only a person can check.
- Mapped values: 683. Read from a script's output: 663; from the plan or rule that set it: 12; from a write-up only: 0; from a local copy of a sibling repository's figure: 0; hand-checked: 8.
- Tags read in `paper/draft.md`: 343.
- Tags read in `paper/tables/countries.md`: 142.
- Tags read in `paper/tables/overlap.md`: 28.
- Tags read in `paper/tables/rates.md`: 45.
- Result: 0 mismatch(es), 1 tie(s), 0 error(s).

## Mismatches

None.

## Ties

The stored value lies exactly halfway between two printed values. It was rounded when it was stored, so it cannot decide the last digit.

| Claim | Printed | Evidence | Where | Note |
|---|---|---|---|---|
| L09 | 3.31 | 3.315 | `study/deal-comparison/full-100k/results.json`: `/companion`, `ci_site/0` | The stored bound, 3.315, is a tie. In an exact repeat of the seeded run with more decimals (2026-12-07; findings.md, "Unrounded companion figures") it is 3.31476, so 3.31. |

## Errors

None.
