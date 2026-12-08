# Scope and limits

What the run and its sources can and cannot show. The paper's limits (Section 6) rest on these statements.

- **What was asked.** One request per bare registrable domain. That answers whether the root is listed; a listing of a subdomain alone is missed.
- **One snapshot per run.** Each name was asked once. No run dates when an entry was added or removed.
- **No mechanism.** The list is Anthropic's. Nothing here says how entries are chosen or why any site is on it, and every result is an association.
- **Ties overlap.** Owners with a deal, owners that sued, sites that opted out of Common Crawl and large news chains are partly the same sites (the overlap rows of `study/deal-comparison/full-100k/results.json`). The associations are not independent of each other or of news status.
- **Dates of the sources.** The endpoint was asked on 2026-11-12/13. The Wikidata owner families were read on 2026-11-13/14 (`data/raw/wikidata-owners-20261113`, `data/raw/wikidata-owner-classes-20261114`). The Common Crawl opt-out ledger is the version updated on 2026-12-02. The dates of UT1 and of the USTR reviews are in `study/ut1-categories.md` and `study/copyright-services.md`.
- **Model labels.** The Haiku labels are read from the domain name alone and are unvalidated, and Claude supplies both the labels and the endpoint under study. A repeat run on 200 names (`data/derived/haiku-repeat-columns.csv`) measures consistency, not accuracy.
