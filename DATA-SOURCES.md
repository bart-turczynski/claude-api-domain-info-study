# Data sources and their terms

The study's own data is under CC BY 4.0. What comes from others keeps its source's terms. "None stated" means that no license was found, not that the data is free of rights.

| Source | Where it is here | Date | Terms |
|---|---|---|---|
| [Tranco list PY2NJ](https://tranco-list.eu/list/PY2NJ), top 100,000 | `inputs/tranco/`, and the domain column of most tables | 2026-11-11 | None stated for the list |
| `domain_info` answers | `data/raw/domaininfo-tranco-PY2NJ/`, `data/derived/domaininfo-*` | 2026-11-12/13 | Collected by this study |
| [Wikidata](https://www.wikidata.org/) | `data/raw/wikidata-*`, `data/derived/wikidata-*`, `data/derived/owner-families.csv`, part of `study/copyright-services-*` | Dump of 2026-11-09; queries of 2026-11-13/14 and 2026-12-04 | CC0 1.0 |
| [Curlie](https://curlie.org/), categories per domain | `data/derived/curlie-columns.csv` | 2026-02-02 | CC BY 3.0. With content from Curlie.org - the largest human-edited directory of the web |
| [Chrome UX Report](https://developer.chrome.com/docs/crux), countries per domain | `data/derived/crux-features.csv` | 2026-10 | CC BY 4.0, Google |
| [Blacklists UT1](https://dsi.ut-capitole.fr/blacklists/), Fabrice Prigent, Université Toulouse Capitole | `data/raw/ut1-20261204/`; adapted in `study/ut1-categories*.csv` | 2026-12-03 | CC BY-SA 4.0, for the adapted tables too |
| [Public Suffix List](https://publicsuffix.org/list/) | `data/raw/psl-20261113/` | 2026-11-13 | MPL 2.0 |
| [Common Crawl Opt-Out Ledger](https://commoncrawl.org/blog/common-crawl-foundation-opt-out-registry) | `data/raw/commoncrawl-optout-20261202/`, cut to the top 100,000 | 2026-12-02 | None stated |
| USTR, Reviews of Notorious Markets 2021 to 2025 | `study/copyright-services-*`: names and domains listed in the reports | Retrieved 2026-12-03/04 | None stated; reports of a US government agency |
| [World Bank](https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD), GDP per person | `log_gdp` in `study/country-explain/countries*.csv` | 2026-11-11 | CC BY 4.0 |
| [Cultural distance](https://world.culturalytics.com/table), Muthukrishna et al. 2020, doi:10.1177/0956797620916782 | `cfst_us` in `study/country-explain/countries-cfst.csv`: distance from the United States only | Downloaded 2026-12-03 | None stated |
| [UN M49](https://unstats.un.org/unsd/methodology/m49/) country groups | `config/country-m49.csv` | 2026-11-20 | None stated |
| Labels by Claude Haiku 5.5 | `data/derived/haiku-*` | 2026-11-13 | Made for this study; unvalidated |
| Deal and lawsuit records | `study/deal-frame/`, `study/dispute-comparison/`, `study/country-explain/research/deals.csv` | 2026-12-03/05 | Compiled by this study from public pages, each row with its address |

Results taken from the sibling projects are in `study/siblings/`. Their data and terms are in [agent-view-study](https://gitlab.com/bart-turczynski/agent-view-study) and [news-ai-access-study](https://gitlab.com/bart-turczynski/news-ai-access-study).
