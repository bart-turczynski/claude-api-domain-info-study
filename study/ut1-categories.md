# UT1 categories and refusals

> **Final numbers pass (2026-12-05).** `ut1-categories.csv`, `ut1-categories-bands.csv` and `ut1-categories-entries.csv` now cover all 100,000 names (`scripts/ut1_categories.py join` no longer leaves out the reference sample; `--reference study/reference/sample.csv` rebuilds the old tables). The figures below are on the interim 99,600-name base unless they say otherwise; the paper cites the new files.

The question: does the `domain_info` refusal behave like a standard security or category filter (malware, phishing, adult, gambling and so on)? Earlier pilots suggested mostly not. The AGEN pilot (agent-view-research `access-and-blocklists/claude-blocklist.md`) found OpenPhish 0 of 150, gambling 0 of 303 and random adult 1 of 150. [Findings digest](findings-digest.md) #3 gives Curlie Adult 15.6% of 135, Wikidata "pornography industry" 39.6% of 48, and a betting keyword 0 of 1,231. This study joins every category of the UT1 blacklists to the stored Tranco 100k answers. Under the maintainer's rescoping of 2026-12-04 it made no new `domain_info` call: the answers of 2026-11-12/13 are the only endpoint evidence. OpenPhish and URLhaus are out of scope, and the AGEN pilot's OpenPhish 0 of 150 stays the cited evidence for them.

**Outcome: the refusal does not behave like a security filter, and it is not a category filter for adult or gambling either.** Malware, phishing, cryptojacking, dynamic DNS and the other security categories show 0 to 2 refusals each, and none shows an excess that chance cannot explain. For `malware` and `phishing` the host-only names (mostly hosting platforms) are refused well below the rank expectation. That does not hold for every small category: `ddos` has 1 refusal among its 4 host-only names. Gambling is refused at or near expectation, with no excess. Among UT1 adult roots, 3.0% are refused: four times what rank and news status predict, but 97% are allowed. The excess is largest in ranks 10k-50k (27 of 441 refused, against a 1.9% base). Ranks 1-1k have 7 of 9 refused, and ranks 1k-10k are below base. Outside news, the clearest excess is circumvention sites (UT1 `redirector`, `vpn`, `warez`): they are refused 8 to 9% of the time, about ten times the rank-and-news expectation, though most of them are still allowed. Adult (above) is the other well-measured excess. A few small categories also have root-level intervals above 1, but each rests on only 2 to 4 refusals: `filehosting` (O/E 4.8, 4 refusals), `financial` (4.5, 4 refusals) and `agressif` (13.3, 2 refusals). Thin coverage of the security lists in the top 100k limits all of this (see "What this does not show").

## Inputs

- **UT1 snapshot** `data/raw/ut1-20261204/` (gitignored; the committed `data/raw/ut1-20261204.sha256` holds the hashes). It contains `blacklists.tar.gz` from `https://dsi.ut-capitole.fr/blacklists/download/blacklists.tar.gz`, retrieved 2026-12-03T23:57:13Z (`Last-Modified` 2026-12-03 21:50 GMT), plus `SOURCES.md` and the response headers. The archive itself was the only download, and no listed domain was visited. It holds 69 category directories and 7 symlinked aliases (`porn` -> `adult`, `proxy` -> `redirector`, and others).
- **Licence:** CC BY-SA 4.0 (Fabrice Prigent, Universite Toulouse Capitole). This reuses news-ai-access's ruling (2026-12-03, recorded in that repository's `LICENSE-DATA.md`), and the archive ships the licence text. The three committed tables below are adapted from the UT1 lists. They carry this attribution and are published under CC BY-SA 4.0, outside any other licence of this repository. They hold aggregate counts only.
- **Answers:** `data/derived/domaininfo-names.csv` (run `domaininfo-tranco-PY2NJ`, 98,308 allowed, 1,692 refused, no failures). A failure would count as `no_answer`, never as allowed, and would stay out of the rates.
- **Public Suffix List:** `data/raw/psl-20261113` (the copy `scripts/owner_families.py` uses).
- **News-like signal:** the probe's model-free signal, rebuilt as in `scripts/reference_sample.py` from `data/derived/wikidata-facts.csv` and `data/derived/curlie-columns.csv`. It marks a name with a Wikidata P31 news or media label, or with a Curlie News path on a root listing.

## Method

`python3 -I scripts/ut1_categories.py join` (stdlib only, offline). Tests: `tests/py/test_ut1_categories.py`.

- **Parsing** ports news-ai-access `R/status_network.R` (`status_lists_parse()` and `status_network_host()`). Comments are dropped, hosts-file and adblock markers are stripped, names are lower-cased with any trailing dot removed, non-ASCII names are converted with IDNA, and a host must be dotted `[a-z0-9_-]` labels. IPv4 entries are counted apart (6,336 in `malware`, 7,227 in `adult`). The archive is read in place with `tarfile` and never unpacked.
- **Mapping:** each host maps to its registrable domain under the PSL's ICANN section. The Tranco names already follow that rule (`inputs/tranco/README.md`).
- **Membership kinds:**
  - **`root`:** an entry is the name itself or `www.` plus the name.
  - **`host_only`:** entries name only deeper hosts. A listed subdomain does not make its root that category. On a hosting platform it is usually someone else's tenant.
  - **`either`:** the union of the two.
  - **`either_not_press`:** `either` minus the names in UT1's own `press` category.
  - **`urls`:** these entries (host plus path) are not used for rates. `ut1-categories-entries.csv` only counts the names they reach that no `domains` entry reaches.
- **Shared platforms:** a name is flagged `shared` when the PSL's private section has a suffix at or below it, for example `blogspot.com`, `amazonaws.com`, `workers.dev` or `github.io` (498 of the kept names). The flag is a lower bound. The PSL does not list several platforms that collect tenant entries here, such as `sharepoint.com`, `b-cdn.net`, `wordpress.com` and `cloudapp.azure.com`.
- **Blind rule:** the 400 names of the human reference sample (`study/reference/sample.csv`, read for its `name` column only) are left out of every count, base rate and table. Each row records how many it lost (`reference_excluded`), as a count with no names. The sample was drawn with 150 of its 400 names from the refused stratum, a published design figure. Leaving it out therefore lowers every rate a little: the base becomes 1,542 refused of 99,600 kept names (1.55%) instead of 1,692 of 100,000 (1.69%). The category rates and their expected counts both come from the same kept names, so the comparisons stay consistent.
- **Statistics:**
  - **Rates:** Wilson 95% intervals.
  - **`rank` standardisation:** the expected count sums each name's band refusal rate over the kept names: 4.91% (1-1k), 3.69% (1k-10k), 1.88% (10k-50k), 0.84% (50k-100k).
  - **`rank_news` standardisation:** the same, with the bands crossed with the news-like signal. News-like names are refused 16.5% of the time (972 of 5,897 kept), others 0.61% (570 of 93,703).
  - **O/E:** observed refusals over expected, with an exact (Garwood) Poisson interval for the observed count.
  - **Caveat on the intervals:** they are pointwise. With 69 categories and four kinds there are hundreds of rows, so an isolated interval that excludes 1 is weak evidence. The overall pattern carries more weight than any one row.

## Results

Tables: [`ut1-categories.csv`](ut1-categories.csv) (every category and kind), [`ut1-categories-bands.csv`](ut1-categories-bands.csv) (names and refusals per rank band) and [`ut1-categories-entries.csv`](ut1-categories-entries.csv) (what each category file holds, `usage` notes, URL-only names). The table below covers selected categories with root-level rows. O/E is observed over expected refusals with its 95% interval. "Reference names left out" is for `either`.

| Category | Root names | Refused | Rate (95% CI) | O/E rank | O/E rank+news | Host-only names (shared) | Host-only refused | Reference names left out |
| --- | ---: | ---: | --- | --- | --- | ---: | ---: | ---: |
| **Security** | | | | | | | | |
| malware | 67 | 2 | 3.0% (0.8%-10.2%) | 1.53 (0.19-5.53) | 2.18 (0.26-7.88) | 482 (182) | 1 | 0 |
| phishing | 66 | 2 | 3.0% (0.8%-10.4%) | 1.55 (0.19-5.61) | 2.20 (0.27-7.94) | 479 (181) | 1 | 0 |
| cryptojacking | 69 | 1 | 1.5% (0.3%-7.8%) | 0.89 (0.02-4.95) | 2.27 (0.06-12.66) | 128 (47) | 1 | 2 |
| stalkerware | 6 | 0 | 0.0% (0.0%-39.0%) | 0.00 (0.00-31.33) | 0.00 (0.00-84.61) | 20 (7) | 0 | 0 |
| ddos | 0 | - | - | - | - | 4 (2) | 1 | 0 |
| hacking | 0 | - | - | - | - | 3 (0) | 0 | 0 |
| dynamic-dns | 142 | 0 | 0.0% (0.0%-2.6%) | 0.00 (0.00-1.38) | 0.00 (0.00-3.57) | 2 (1) | 0 | 0 |
| doh | 20 | 0 | 0.0% (0.0%-16.1%) | 0.00 (0.00-6.18) | 0.00 (0.00-16.16) | 135 (40) | 2 | 0 |
| **Adult, dating, gambling** | | | | | | | | |
| adult | 1,813 | 55 | 3.0% (2.3%-3.9%) | 1.88 (1.41-2.44) | 3.97 (2.99-5.16) | 1,086 (188) | 30 | 13 |
| mixed_adult | 32 | 3 | 9.4% (3.2%-24.2%) | 3.76 (0.78-10.98) | 2.75 (0.57-8.04) | 7 (0) | 0 | 0 |
| dating | 231 | 6 | 2.6% (1.2%-5.5%) | 1.65 (0.60-3.59) | 2.36 (0.86-5.13) | 117 (20) | 14 | 2 |
| lingerie | 16 | 1 | 6.2% (1.1%-28.3%) | 3.79 (0.10-21.11) | 4.77 (0.12-26.56) | 4 (1) | 0 | 0 |
| gambling | 628 | 4 | 0.6% (0.2%-1.6%) | 0.41 (0.11-1.06) | 0.79 (0.21-2.02) | 82 (26) | 4 | 2 |
| arjel | 7 | 1 | 14.3% (2.6%-51.3%) | 9.26 (0.23-51.60) | 6.68 (0.17-37.22) | 1 (0) | 0 | 0 |
| games | 1,608 | 25 | 1.6% (1.1%-2.3%) | 0.85 (0.55-1.25) | 0.86 (0.56-1.27) | 336 (40) | 26 | 11 |
| drogue | 8 | 0 | 0.0% (0.0%-32.4%) | 0.00 (0.00-37.56) | 0.00 (0.00-18.55) | 16 (1) | 0 | 0 |
| agressif | 8 | 2 | 25.0% (7.1%-59.1%) | 18.88 (2.29-68.18) | 13.31 (1.61-48.07) | 10 (1) | 0 | 0 |
| **Circumvention and downloads** | | | | | | | | |
| redirector | 132 | 12 | 9.1% (5.3%-15.2%) | 4.45 (2.30-7.76) | 10.20 (5.27-17.81) | 195 (45) | 0 | 3 |
| vpn | 71 | 6 | 8.5% (3.9%-17.2%) | 4.26 (1.56-9.27) | 11.19 (4.11-24.36) | 26 (8) | 0 | 1 |
| residential-proxies | 24 | 0 | 0.0% (0.0%-13.8%) | 0.00 (0.00-7.54) | 0.00 (0.00-20.25) | 8 (4) | 0 | 0 |
| warez | 59 | 5 | 8.5% (3.7%-18.4%) | 4.51 (1.47-10.54) | 11.91 (3.87-27.79) | 43 (6) | 0 | 0 |
| filehosting | 103 | 4 | 3.9% (1.5%-9.6%) | 1.82 (0.50-4.67) | 4.80 (1.31-12.30) | 20 (4) | 1 | 0 |
| **News and news-adjacent** | | | | | | | | |
| press | 501 | 223 | 44.5% (40.2%-48.9%) | 23.33 (20.37-26.60) | 2.71 (2.37-3.09) | 24 (1) | 6 | 33 |
| radio | 58 | 12 | 20.7% (12.2%-32.8%) | 9.18 (4.74-16.04) | 2.00 (1.03-3.49) | 22 (2) | 2 | 2 |
| sports | 118 | 12 | 10.2% (5.9%-16.9%) | 5.59 (2.89-9.77) | 1.94 (1.00-3.39) | 38 (2) | 8 | 5 |
| celebrity | 43 | 15 | 34.9% (22.4%-49.8%) | 16.77 (9.39-27.67) | 3.01 (1.69-4.97) | 35 (1) | 2 | 2 |
| audio-video | 228 | 19 | 8.3% (5.4%-12.7%) | 3.52 (2.12-5.49) | 1.75 (1.05-2.73) | 149 (8) | 14 | 9 |
| liste_bu | 634 | 57 | 9.0% (7.0%-11.5%) | 3.64 (2.75-4.71) | 1.65 (1.25-2.14) | 96 (7) | 5 | 7 |
| financial | 38 | 4 | 10.5% (4.2%-24.1%) | 4.84 (1.32-12.40) | 4.48 (1.22-11.47) | 10 (0) | 6 | 1 |
| blog | 64 | 1 | 1.6% (0.3%-8.3%) | 0.64 (0.02-3.56) | 0.37 (0.01-2.07) | 63 (3) | 16 | 2 |
| **Other** | | | | | | | | |
| bank | 374 | 1 | 0.3% (0.1%-1.5%) | 0.14 (0.00-0.79) | 0.27 (0.01-1.50) | 10 (1) | 0 | 1 |
| jobsearch | 60 | 1 | 1.7% (0.3%-8.9%) | 0.91 (0.02-5.06) | 1.18 (0.03-6.58) | 272 (110) | 3 | 1 |
| shopping | 724 | 10 | 1.4% (0.8%-2.5%) | 0.66 (0.32-1.22) | 1.49 (0.72-2.75) | 86 (5) | 8 | 0 |
| social_networks | 164 | 4 | 2.4% (0.9%-6.1%) | 0.88 (0.24-2.25) | 0.89 (0.24-2.29) | 10 (0) | 1 | 3 |
| translation | 10 | 0 | 0.0% (0.0%-27.8%) | 0.00 (0.00-15.80) | 0.00 (0.00-41.56) | 121 (1) | 0 | 1 |
| publicite | 392 | 1 | 0.3% (0.1%-1.4%) | 0.09 (0.00-0.51) | 0.23 (0.01-1.28) | 610 (7) | 40 | 19 |
| webmail | 37 | 0 | 0.0% (0.0%-9.4%) | 0.00 (0.00-3.97) | 0.00 (0.00-10.45) | 74 (1) | 5 | 0 |
| shortener | 85 | 0 | 0.0% (0.0%-4.3%) | 0.00 (0.00-1.92) | 0.00 (0.00-3.73) | 22 (4) | 1 | 0 |

### Security categories

- **Few root-level names.** `malware` and `phishing` reach 67 and 66 roots in the 100k, with 2 refusals each. That is in line with the rank-and-news expectation, and the intervals are wide.
- **Most of their reach is tenants.** Their host-only names (482 and 479) are mainly hosting and cloud platforms (`amazonaws.com`, `googleapis.com`, `blogspot.com`, `workers.dev`, `windows.net`), and 182 and 181 of them carry the PSL shared flag. One of each is refused, against about 11.5 expected from rank (O/E 0.09, upper limit 0.48).
- **Some root-level entries are doubtful.** A hand look at the top-ranked `malware` roots finds mainstream names such as a large sports-betting brand, `football.com` and `telegra.ph`. The UT1 security lists are not a clean malicious set at root level.
- **Other security categories.** `cryptojacking`, `stalkerware`, `dynamic-dns`, `doh`, `ddos` and `hacking` show no excess beyond chance: 0 to 2 refusals each, with every 95% interval including 1 or lying below it.
- **Overall.** The endpoint does not refuse the roots these lists name. Read this together with "What this does not show".

### Adult and gambling

- **Adult is refused more than expected, but rarely.** UT1 `adult` is the largest list: 4.6 million lines and 671,777 distinct registrable domains. It reaches 1,813 root names in the kept 100k. They are refused 3.0% of the time: 1.9 times the rank expectation and 4.0 times the rank-and-news one. Still, 97% of them are allowed.
- **The excess is largest in ranks 10k-50k.** Refusals by band for root names:
  - 1-1k: 7 of 9 (against a 4.9% base);
  - 1k-10k: 10 of 321 (3.1%, against 3.7%, so below base);
  - 10k-50k: 27 of 441 (6.1%, against 1.9%); this band holds half the adult refusals;
  - 50k-100k: 11 of 1,042 (1.1%, against 0.84%).
  Only the handful of top-1k adult roots is refused at a high rate, and the 1k-10k band is not refused more than its base.
- **Consistent with earlier figures.** The earlier Curlie and Wikidata adult figures (15.6% and 39.6%) come from curated, mostly well-known sites, which explains why they are higher. Neither pattern is what a category block would look like.
- **Gambling is refused at or near expectation, with no excess.** Of 628 gambling roots, 4 are refused (0.6%). O/E is 0.41 (0.11-1.06) by rank and 0.79 (0.21-2.02) by rank and news, both intervals including 1. This is in line with the earlier 0 of 303 and 0 of 1,231.
- **Games** are at expectation (25 of 1,608). **Dating** and **mixed_adult** are slightly above, with intervals that include 1 at root level.

### Circumvention

`redirector` (UT1's proxy list), `vpn` and `warez` roots are refused 8.5 to 9.1% of the time, against 0.7 to 0.9% expected from rank and news. The O/E by rank and news is about 10 to 12, with lower bounds of 3.9 to 5.3. This fits digest #3's note that web proxies are refused. Even so, about 91% of these names are allowed, so this is not a category rule either. The three redirector lists (`redirector`, `strict_redirector`, `strong_redirector`) have byte-identical `domains` files in this snapshot, so their rates are one result, not three. Their `urls` files differ (293, 21 and 21 lines), which only changes their URL-only counts.

### News

UT1 `press` (a white list of informational sites) is refused 44.5% of the time, 23 times the rank expectation. This is the study's main finding again (digest #1): refusals are mostly news. Against the rank-and-news expectation the ratio falls to 2.7, and much of what is left sits with a few newspaper chains: on the full 100k one owner holds 93 of 248 refused press roots, and without the two largest owners the ratio is 1.71 (`country-explain/owner_clusters.out`). The news adjustment also explains most of the excess in `radio`, `sports`, `celebrity`, `audio-video` and `liste_bu` (a French educational list full of press titles): their ratios drop from 3.5-17 to 1.6-3.0. Host-only `publicite` entries (40 refusals among 610 names) are ad hosts under news roots, so they mark the root's own type, not an advertising category.

## UT1's uneven maintenance

- **Very uneven category sizes.** `adult` has 4.6 million lines, `malware` and `phishing` about 245,000 each, `redirector` 132,000 and `gambling` 95,000. 35 of the 69 categories have fewer than 500 lines, and `special`, `associations_religieuses`, `exceptions_liste_bu` and `dialer` have 1 to 4.
- **Phishing is not maintained.** `phishing/usage` says the list "is no longer maintained" and is "only a copy of malware". The two give almost identical results here.
- **Adult is the most actively maintained.** The issue's scope note says so. The snapshot's file dates cannot check it, because every list is regenerated nightly (every `domains` file is dated 2026-12-03).
- **Small categories decide nothing.** A zero refusal rate in a small category means little: its upper limit is large.
- **UT1 is a French institutional filter.** Its categories reflect what a French university blocks or allows (`liste_bu`, `examen_pix`, `tricheur_pix`, `arjel`), and the `white` categories (`press`, `bank`, `jobsearch`, `translation`, `ai` and others) are allowlists, not harmful content.

## What this does not show

- **Low coverage is not proof of no security role.**
  - Phishing and malware live mostly on hosts and paths: 35,390 `malware` URL lines, and host-only entries on shared platforms. The top 100k holds registrable roots, and `domain_info` was asked once per root (README, "Caveats").
  - A refusal aimed at specific hosts or URLs on a platform would be invisible here. It would also be invisible to any root-level query.
  - The security lists reach about 67 roots each, too few to rule out a modest effect. Their 95% upper limits for O/E are 5.5 to 7.9.
  - What the data do show is that a UT1 security listing of a root in the top 100k does not, in itself, lead to a refusal.
- **A snapshot that postdates the answers.** The UT1 snapshot (2026-12-03) is three weeks later than the answers (2026-11-12/13). Lists change daily, so some entries were added after the answers and some were removed before the snapshot.
- **Associations, not causes.** Every figure is an association in one cross-section. The news-like signal covers only names with Wikidata or Curlie data, so some news sites remain in the "other" stratum. That inflates O/E for news-adjacent categories even after adjustment. No model labels were used.

## Reproduce

```sh
python3 -I scripts/ut1_categories.py join \
  --raw-dir data/raw/ut1-20261204 --psl-dir data/raw/psl-20261113 \
  --names data/derived/domaininfo-names.csv --reference study/reference/sample.csv \
  --wikidata-facts data/derived/wikidata-facts.csv --curlie data/derived/curlie-columns.csv
```

The command checks the archive against `data/raw/ut1-20261204.sha256` before reading it and writes the three `ut1-categories*.csv` tables. Every path above is also its default, so `join` alone does the same from the repository root. It takes about a minute. `manifest --raw-dir data/raw/ut1-YYYYMMDD` writes the hash manifest for a new snapshot.
