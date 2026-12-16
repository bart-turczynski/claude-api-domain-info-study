# claude-api-domain-info-study

Code, data and source of the paper ["What Claude will not fetch"](https://www.alphaxiv.org/abs/2612.anthropic-api-web-domain-info-tranco) (DOI: [10.83249/tdbz-5253](https://doi.org/10.83249/tdbz-5253)). On 2026-11-12/13 the study asked Claude's `domain_info` endpoint (`https://api.anthropic.com/api/web/domain_info`) about each domain of the Tranco top 100,000. It refused 1,692 of them. The paper describes which ones, and what they have in common.

## Reproduce

Everything is rebuilt from stored data. Nothing is downloaded and the endpoint is not asked.

1. Clone this repository and its two siblings into one folder:

   ```
   git clone https://gitlab.com/bart-turczynski/claude-api-domain-info-study
   git clone https://gitlab.com/bart-turczynski/agent-view-study
   git clone https://gitlab.com/bart-turczynski/news-ai-access-study
   cd claude-api-domain-info-study
   ```

2. Unpack the data archive from Zenodo (<https://doi.org/10.5281/zenodo.24904749>) here, so that its `data/` merges with the one in the repository, and check it:

   ```
   shasum -a 256 -c data/SHA256SUMS
   ```

3. Rebuild:

   ```
   python3 rebuild.py
   ```

`rebuild.py` runs every analysis, then the tables, the figures, the check of each number in the paper against its result, and the paper itself (`paper/build/`). It ends by comparing the hash of each result with the one in `study/results.sha256`: "N of N results are the same: OK".

- `--quick` leaves out the one slow test (about 20 minutes). `--no-paper` stops before the PDF. `--list` prints the steps.
- The results need Python 3.9 or later (no packages) and R with mgcv and jsonlite. `renv.lock` holds the R versions used (R 4.6.2).
- The figures need the TeX font Latin Modern. The paper needs pandoc, XeTeX with the packages hyperxmp, ifmtarg and oberdiek, and qpdf.

## Replicate

Asking the endpoint again, or reading the sources again, is a replication. The blocklist, the web and the sources change, so results may differ.

- `Rscript run.R --refetch` asks the endpoint (about 21 hours, one request at a time; settings in `config/domaininfo.dcf`).
- The scripts that read the other sources are in `scripts/`; each explains its use at the top. Some need an account or a paid API.

## What is here

| Folder | What it holds |
|---|---|
| `paper/` | The paper's source, tables and figures. `claims.csv` lists every claim with its source; `claims-map.csv` says which cell of which result each number comes from |
| `scripts/`, `R/`, `study/**/*.py`, `study/**/*.R` | The code |
| `study/` | The results, the plans and rules fixed in advance, the records of deals and lawsuits, the human labels, and a note on the method of each analysis |
| `data/`, `inputs/` | The stored data. Large files are in the archive |

Start with `study/limits.md` for what the run can and cannot show.

**Plans.** `study/deal-comparison/plan.md`, `study/dispute-comparison/plan.md`, `study/country-explain/prereg-eu-2026-12-03.md`, `study/country-rule.md`, `study/country-pooling-model.md` and `study/labels.md` were written before the results they govern, as the paper's status table describes. Amendments are marked. Only internal references were removed.

**Reading the notes.** They were written during the work, in a private repository. "The maintainer" is the author, "the probe" is a first look at the answers, and commit codes, tests and a few files they mention are not published. Where a note and the paper differ, the paper is newer.

## What is left out

- Copies of web pages, and the passages copied from them as evidence. The deal and lawsuit records still quote a few short phrases from announcements and page footers. `study/country-explain/eu-owner-pages.csv` lists the address, date and hash of each page read for the owner record.
- The free-text notes of the human labels, since some quote pages.
- The entries of the Common Crawl opt-out ledger for sites outside the top 100,000. No result uses them.
- 150 phishing hostnames from OpenPhish, whose terms do not allow sharing. The paper reports the outcome only.

## Licenses

Code: MIT (`LICENSE`). The paper and the study's own data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party data keeps its own terms, and the tables adapted from UT1 are under CC BY-SA 4.0: see `DATA-SOURCES.md`.
