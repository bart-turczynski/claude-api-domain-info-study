# Tranco list PY2NJ, top 100,000

`tranco_PY2NJ-top100k.csv`: the first 100,000 rows (`rank,domain`, no header) of the Tranco standard daily list **PY2NJ**, downloaded 2026-11-12 from `https://tranco-list.eu/download/PY2NJ/1000000`.

| | |
|---|---|
| List id | `PY2NJ` (permanent citation: `https://tranco-list.eu/list/PY2NJ`) |
| Created | 2026-11-11T22:00:02Z |
| Window | 2026-10-13 to 2026-11-11 (30 days), Dowdall combination |
| Providers | CrUX, Farsight, Majestic, Cloudflare Radar, Umbrella |
| Filters | pay-level-domain filter on (`filterPLD: on`), no TLD filter |
| SHA-256 of the full 1M download | `71d782050b0e0bdedce295ab14d2eb6e5c75d0e04cda1ac6493dce28ce6266cc` |
| SHA-256 of this file | `7b3b5a453b5cb4124dd85a35f34c3327b94b2efd9c928961176a581b8b3bb7d5` |

The list id came from `https://tranco-list.eu/api/lists/date/latest?subdomains=false`.

Checked on 2026-11-12: ranks run 1 to 100,000 with no gap, 100,000 distinct names, all lower-case ASCII host names (no IDN in Unicode form). Every name is a registrable domain under the ICANN section of the Public Suffix List; 426 are themselves suffixes in the PSL's private section (for example `blogspot.com`, `github.io`, `cloudfront.net`), so `pslr::registrable_domain()` with the private section on does not return them unchanged. They are asked as listed.
