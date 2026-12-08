"""Write the CrUX country query for one slice of the Tranco list.

Usage: python3 -I scripts/crux_query.py <tranco.csv> <slice 0-based> <n slices> <yyyymm>

Prints SQL on stdout. Read-only: it only SELECTs from the public
chrome-ux-report.experimental.country table. Instead of a regex alternation
(too large at 50k names) it equi-joins each origin host's 2-4 label suffixes
to the slice's names, which are passed as one space-separated string.
"""
import sys

path, k, n, yyyymm = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
names = [l.rstrip("\n").split(",", 1)[1] for l in open(path)]
size = -(-len(names) // n)
part = names[k * size:(k + 1) * size]
assert part and all(" " not in x and "'" not in x and "\\" not in x for x in part)
max_labels = max(x.count(".") + 1 for x in names)
suffixes = ",\n    ".join(
    "REGEXP_EXTRACT(host, r'((?:[^.]+[.]){%d}[^.]+)$')" % (j - 1)
    for j in range(2, max_labels + 1))
print(f"""WITH names AS (
  SELECT name FROM UNNEST(SPLIT('{' '.join(part)}', ' ')) AS name
),
base AS (
  SELECT country_code,
         REGEXP_EXTRACT(origin, r'^https?://([^/:]+)') AS host,
         experimental.popularity.rank AS rank
  FROM `chrome-ux-report.experimental.country`
  WHERE yyyymm = {yyyymm}
),
cand AS (
  SELECT country_code, host, rank, suffix
  FROM base, UNNEST([
    {suffixes}
  ]) AS suffix
  WHERE suffix IS NOT NULL
)
SELECT name AS domain, country_code, MIN(rank) AS best_rank, COUNT(DISTINCT host) AS n_hosts
FROM cand JOIN names ON cand.suffix = names.name
GROUP BY 1, 2""")
