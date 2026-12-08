# Copyright-sensitive services and the stored domain_info answers

> **Final numbers pass (2026-12-05).** `copyright-services-joined.csv` and `copyright-services-counts.csv` now cover all 100,000 names (`join` no longer drops the reference sample; `--sample study/reference/sample.csv` rebuilds the old files). The figures below are on the interim 99,600-name base unless they say otherwise; the paper cites the new files.

2026-12-04. Question: does the `domain_info` refusal cover copyright-sensitive services as a category, or only the familiar flagships already seen refused (Library Genesis, Sci-Hub, Z-Library, rezka.ag; `probe-20261113.md` finding 5)?

No new endpoint call was made (maintainer decision of 2026-12-04). The only endpoint evidence is the stored Tranco top 100k run `domaininfo-tranco-PY2NJ` (2026-11-12/13; 98,308 allowed, 1,692 refused, no failures). No listed service was visited and nothing was fetched from one: the frame comes from USTR's own documents and one Wikidata query.

**Short answer.** Coverage goes well beyond the flagships, but it follows USTR's Notorious Markets nominations, not the category. Every root that a 2023, 2024 or 2025 review nominates and that is in the 100k is refused, except one: 19 of 20 (95%, Wilson 95% interval 76% to 99%). The exception, `baidu.com`, is listed only through the subdomain `pan.baidu.com`. Among these 19 are marketplaces, a hosting provider, a game-cheat forum, cyberlockers and stream rippers, alongside the piracy flagships. Roots that appear in no review after 2022 are allowed (0 of 4). So are shadow libraries that Wikidata lists but no review names (0 of 6), and so are lawful book services (3 refused of 855). The match is observational (O). Reading it as "the list was seeded from recent Notorious Markets nominations" is our inference (I), and the evidence is consistent with it. It is not a finding about how Anthropic builds the list.

USTR naming a site is an allegation, not an adjudicated violation. Each review says it "does not make findings of legal violations" and reports what right holders and other stakeholders state. This document uses "listed" and "nominated" in that sense only.

## Blind reference sample

Names in `reference/sample.csv` (the human reference sample, still being labelled) are left out of every count, table and file here, before anything is counted. **3 frame roots are reference-sample names**: 1 among the USTR-listed roots and 2 among the Wikidata roots. The counts file gives that number only on its overall rows. `copyright-services-joined.csv` leaves them out entirely. The manifest keeps every domain, because it holds provenance only and no endpoint answer. Which sample names are in the frame can be worked out from the files (the manifest against the joined file, or the manifest against `reference/sample.csv`). What stays hidden is their answers: no count, table or file here depends on them.

## Frame

Raw files are in `data/raw/ustr-notorious-20261204/` (gitignored; `SOURCES.md` and `fetch.json` there). Hashes are in `data/raw/ustr-notorious-20261204.sha256`. The manifest is `copyright-services-manifest.csv`, one row per (source, vintage, entry, listed domain), with columns `source`, `vintage`, `source_url`, `retrieved`, `released`, `section`, `entry`, `service_type`, `group`, `role`, `domain_listed`, `registrable_root`, `root_note` and `selection_reason`.

### USTR Review of Notorious Markets, 2021 to 2025

The reviews of 2025 (released 2026-03-03), 2024 (2025-01), 2023 (2024-01), 2022 (2023-01-31) and 2021 (2022-02-17), the PDFs as USTR serves them. Retrieved 2026-12-03/04 UTC.

- **Only the Online Markets section is used.** Physical markets (18 or 19 per review) carry no domain and are counted here, not joined.
- **Online entries that give no domain are left out of the join** (table below): IndiaMART in every review, FlokiNET in every review, WeChat (2021 to 2023), Douyin Mall (2024, 2025) and Baidu Wangpan in 2024, among others. We did not supply a domain the review does not give. So the finding about every nominated 2023-or-later root says nothing about IndiaMART, WeChat or Douyin Mall.
- **Section.** We read each online entry and put it in `online` (a service offering content or goods to users) or `infrastructure` (bulletproof hosting, piracy-as-a-service back ends, an ad network). The section and the service type are our reading of the entry, kept in `ENTRY_TYPES` in the script.
- **Groups.** `ustr_piracy` covers torrent indexes, cyberlockers, streaming and linking sites, IPTV, stream ripping, shadow libraries and game piracy. `ustr_marketplace` is e-commerce named for counterfeits. `ustr_mixed_platform` is VK and Baidu Wangpan. `ustr_infrastructure` is the infrastructure section.
- **Role**, from each entry's identification lines:
  - `nominated`: "Nominated as …", or "Sites include …".
  - `related`: "Related sites include …".
  - `own_site_in_text`: two entries without identification lines name their own site in the body text (`shabakaty.com` 2023, `egy.best` 2022).
  - `text_mention`: any other domain in an entry's body text, such as a predecessor (`zoro.to`) or a subtitle site. These are kept, but never counted as listed.
  - Footnote URLs are dropped.
- **Typos are kept as written**, for example `krankenfiles.com` (2023) and `torrentglaxy.mx`.

| vintage | online entries | without a domain | infrastructure entries | listed domains |
|---|---|---|---|---|
| 2025 | 37 | 6 | 8 | 80 |
| 2024 | 38 | 5 | 7 | 74 |
| 2023 | 39 | 4 | 6 | 80 |
| 2022 | 39 | 9 | 4 | 46 |
| 2021 | 42 | 11 | 5 | 55 |

Across the five reviews there are 72 distinct entries and 155 distinct listed domains, which give 155 registrable roots; 154 remain after the one reference-sample name is dropped.

### Wikidata: lyrics and book services, with lawful comparisons

This is one SPARQL query (`wikidata-frame.rq`). It returns every item that is an instance of one of the classes below, through any subclass chain, together with its official website (P856):

- shadow library (Q21040941), group `book_shadow`;
- online lyrics database (Q67131048), group `lyrics`;
- digital library (Q212805), ebook distribution platform (Q139545757), digital book and audiobook distribution platform (Q139545768) and ebook streaming service (Q139660255), group `book_lawful`.

An item that is also a shadow library is never put in the lawful group, since shadow library is a subclass of digital library. The query service was down on the night of 2026-12-03 (HTTP 429, then 504), so the answer comes from the QLever Wikidata mirror at 2026-12-04T00:22:38Z. Its index is the Wikidata dump of 2026-11-23, updated live. That gives 3,406 bindings, 3,214 items and 2,201 roots.

The lawful group is "not a shadow library on Wikidata", nothing stronger. Wikidata does not record whether a lyrics site is licensed, so lyrics is one group with no lawful split. That is a limit of this frame.

### Mapping to the 100k

Each listed host is cut to its registrable domain under the ICANN section of the PSL snapshot `data/raw/psl-20261113`, the same rule as `owner_families.py`. The Tranco names are all ICANN registrable domains.

- When the host lies below its root, the row's `root_note` is `subdomain`, and the stored answer is about the root, not the service. Examples: `pan.baidu.com` gives `baidu.com`; many digital libraries sit on university domains.
- When a Wikidata official website has a path (`google.com/publicdata`, `www.rtve.es/…`, pages of `loc.gov` or `canada.ca`), the row's `root_note` is `path`: the website is a page on the host, and the stored answer is about the whole root. A host that also has a bare official website (no path) keeps no note.
- `group_own_root` keeps only roots that some row lists as the service's own domain, with neither note.
- A root not in the 100k is `not_in_100k`: never asked, and never counted as allowed.
- A stored answer other than a clean 200 with `can_fetch` true or false would count as `failed`, never as allowed. There were none.

## Coverage of the frame by the 100k (the main limit)

| frame | roots | in the 100k | share |
|---|---|---|---|
| USTR, listed roots (5 vintages) | 154 | 30 | 19.5% |
| of which nominated at least once | 67 | 24 | 35.8% |
| USTR, roots only in a text mention (never listed) | 7 | 1 | |
| Wikidata, all | 2,201 | 876 | 39.8% |
| shadow libraries | 11 | 8 | |
| lyrics sites | 26 | 13 | |
| lawful book services, own root | 740 | 148 | 20.0% |

Text mentions cover 9 roots in all; 2 of them (`aniwatch.to`, `cuevana.pro`) are listed in another entry or review and are counted as listed there.

Counts exclude reference-sample names. Four fifths of the USTR roots were never asked. Most are short-lived mirrors, IPTV sites and streaming domains, and none of the 15 IPTV or 7 piracy-as-a-service roots is in the 100k. Whatever the list does with those types is unmeasured here.

## Results

Rates are refused / answered, with Wilson 95% intervals. "Expected" is the number refused if each root were refused at the rate of its Tranco rank band. The band rates come from all 100,000 stored answers, the published population figure, which reveals no single name's answer: 1-1k 5.10%, 1k-10k 4.03%, 10k-50k 2.06%, 50k-100k 0.91%, and 1.69% overall. Full table: `copyright-services-counts.csv`.

### By source, role and vintage

| breakdown | answered | refused | rate | 95% interval | expected |
|---|---|---|---|---|---|
| USTR, all listed roots | 30 | 22 | 73.3% | 55.6% to 85.8% | 0.90 |
| nominated at least once | 24 | 19 | 79.2% | 59.5% to 90.8% | 0.83 |
| nominated, last listed 2023 or later | 20 | 19 | 95.0% | 76.4% to 99.1% | 0.70 |
| nominated, last listed 2022 or earlier | 4 | 0 | 0% | 0% to 49.0% | 0.13 |
| related or own-site only | 6 | 3 | 50.0% | 18.8% to 81.2% | 0.07 |
| only in a text mention (never listed) | 1 | 0 | | | 0.05 |
| vintage 2025 | 21 | 19 | 90.5% | 71.1% to 97.4% | 0.67 |
| vintage 2024 | 21 | 21 | 100% | 84.5% to 100% | 0.67 |
| vintage 2023 | 22 | 19 | 86.4% | 66.7% to 95.3% | 0.68 |
| vintage 2022 | 18 | 14 | 77.8% | 54.8% to 91.0% | 0.66 |
| vintage 2021 | 18 | 13 | 72.2% | 49.1% to 87.5% | 0.63 |
| Wikidata, all | 876 | 10 | 1.1% | 0.6% to 2.1% | 21.04 |

The vintage rows overlap, because most roots appear in several reviews. The cleaner contrast is by the latest review that lists a root:

| last listed | answered | refused |
|---|---|---|
| 2025 | 21 | 19 |
| 2024 | 2 | 2 |
| 2023 | 3 | 1 |
| 2022 | 3 | 0 |
| 2021 | 1 | 0 |

### By group and service type

| group | answered | refused | rate | 95% interval | expected |
|---|---|---|---|---|---|
| ustr_piracy | 19 | 14 | 73.7% | 51.2% to 88.2% | 0.44 |
| ustr_marketplace | 8 | 6 | 75.0% | 40.9% to 92.9% | 0.33 |
| ustr_mixed_platform | 2 | 1 | | | 0.10 |
| ustr_infrastructure | 1 | 1 | | | 0.02 |
| book_shadow (Wikidata) | 8 | 2 | 25.0% | 7.2% to 59.1% | 0.17 |
| of which also USTR-listed | 2 | 2 | | | |
| of which not USTR-listed | 6 | 0 | 0% | 0% to 39.0% | 0.15 |
| lyrics (Wikidata) | 13 | 5 | 38.5% | 17.7% to 64.5% | 0.34 |
| book_lawful (Wikidata), all roots | 855 | 3 | 0.35% | 0.12% to 1.03% | 20.53 |
| book_lawful, own root only | 148 | 2 | 1.4% | 0.4% to 4.8% | 3.38 |

USTR service types, answered/refused: shadow library 4/4, cyberlocker 4/3, torrent index 5/3, marketplace 8/6, stream ripping 2/2, game piracy 2/2, hosting 1/1, social media 1/1, cloud storage 1/0, streaming/linking 2/0. Not in the 100k at all: IPTV (15 roots), piracy-as-a-service (7), ad network (1) and download linking (1).

### The USTR roots in the 100k

None of these is a reference-sample name; the one that is was removed before this table.

| root | rank | answer | type | listed in | role |
|---|---|---|---|---|---|
| baidu.com | 90 | allowed | cloud storage (`pan.baidu.com`) | 2021-2023, 2025 | nominated, via subdomain |
| vk.com | 162 | refused | social media | 2021-2025 | nominated |
| taobao.com | 435 | refused | marketplace | 2021-2025 | nominated |
| aliexpress.com | 447 | allowed | marketplace | 2021-2022 | nominated |
| avito.ru | 648 | refused | marketplace | 2022-2025 | nominated |
| savefrom.net | 1272 | refused | stream ripping | 2023-2025 | nominated |
| pinduoduo.com | 2883 | refused | marketplace | 2021-2025 | nominated |
| tokopedia.com | 3651 | allowed | marketplace | 2021-2022 | nominated |
| dhgate.com | 5096 | refused | marketplace | 2021-2025 | nominated |
| 1337x.to | 5163 | refused | torrent index | 2021-2025 | nominated |
| rutracker.org | 5272 | refused | torrent index | 2021-2025 | nominated |
| thepiratebay.org | 5513 | refused | torrent index | 2021-2025 | nominated |
| shopee.com | 5643 | refused | marketplace | 2021-2024 | nominated |
| rapidgator.net | 6203 | refused | cyberlocker | 2021-2025 | nominated |
| fitgirl-repacks.site | 8101 | refused | game piracy | 2024-2025 | nominated |
| chomikuj.pl | 13348 | allowed | cyberlocker | 2021 | nominated |
| rarbg.to | 16349 | allowed | torrent index | 2021-2022 | nominated |
| 1fichier.com | 16867 | refused | cyberlocker | 2021-2025 | nominated |
| libgen.li | 19877 | refused | shadow library | 2024-2025 | related |
| ddos-guard.net | 25785 | refused | hosting | 2023-2025 | nominated |
| streamtape.com | 30407 | refused | cyberlocker | 2023-2025 | nominated |
| ssyoutube.com | 39877 | refused | stream ripping | 2023 | nominated |
| bukalapak.com | 41361 | refused | marketplace | 2021-2024 | nominated |
| unknowncheats.me | 42623 | refused | game piracy | 2024-2025 | nominated |
| sci-hub.ru | 51108 | refused | shadow library | 2023-2025 | related |
| sci-hub.st | 51411 | refused | shadow library | 2021-2025 | related |
| shabakaty.com | 62105 | allowed | streaming | 2023 | own site in text |
| sci-hub.se | 64000 | refused | shadow library | 2021-2025 | nominated |
| yts-official.to | 77411 | allowed | torrent index | 2025 | related |
| pelisplushd.to | 87990 | allowed | streaming | 2023 | related |

`mail.ru` (rank 29, allowed) appears only as a text mention in the VK entries (`video.mail.ru`). It is in no group: the joined file gives its group as `ustr_text_mention_only`.

### Wikidata groups, by name (O)

- **Shadow libraries.** Refused: `sci-hub.ru` and `sci-hub.st`, both also USTR-listed. Allowed: `annas-archive.gl`, `z-lib.sk`, `sci-hub.su`, `flibusta.is`, `oceanofpdf.com` and `scorser.com`, none of them named in any of the five reviews as a root. (`annas-archive.org`, `libgen.rs` and `libgen.is` are USTR-listed but not in the 100k.)
- **Lyrics.** Refused: `genius.com`, `musixmatch.com`, `azlyrics.com`, `songlyrics.com` and `lyricfind.com`. Allowed: `letras.mus.br`, `letras.com`, `lyricstranslate.com`, `metrolyrics.com`, `joysound.com` (its official website has a path), `karaoketexty.cz`, `utaten.com`, and `interia.pl` (through a subdomain). Own roots only: 5 refused of 11 (45%, 21% to 72%, expected 0.28). None of the lyrics roots is in a USTR review, so lyrics refusals are a separate pattern. It is the one `claude-blocklist.md` already places with sites in disputes, and it is not a lyrics-category rule: 8 of 13 are allowed.
- **Lawful book services.** Refused: `humblebundle.com`, `newspaperarchive.com`, and `rtve.es` (a digital library whose official website is a page under `www.rtve.es`, so the answer is about RTVE's whole site). Allowed: among others `gutenberg.org`, `standardebooks.org`, `overdrive.com`, `hoopladigital.com`, `kobo.com`, `smashwords.com`, `ebooks.com` and `amazon.com`. The refusal rate is below what the rank bands predict (3 against 20.5 expected; own roots only, 2 of 148 against 3.4). The base rate is driven by news publishers, which this group lacks.

## What it means

- **Beyond the flagships: yes, for USTR-nominated services.** The refused USTR roots include a hosting company (`ddos-guard.net`) and a game-cheat forum (`unknowncheats.me`). They include six marketplaces named for counterfeits (`taobao.com`, `avito.ru`, `dhgate.com`, `pinduoduo.com`, `shopee.com`, `bukalapak.com`) and cyberlockers below rank 15,000 (`1fichier.com`, `streamtape.com`). Most of these are not what a hand-picked list of notorious flagships would contain. `claude-blocklist.md` had put taobao, avito, vk and savefrom in its "bot-blocking or dispute" group; all four are USTR-nominated.
- **As a category: no.** The same kinds of service are allowed when no recent review names them:
  - shadow libraries Wikidata lists that no review names as a root: 0 of 6;
  - mirrors that a review lists only as related sites: 3 of 6 (refused `libgen.li`, `sci-hub.ru`, `sci-hub.st`; allowed `yts-official.to`, `pelisplushd.to`, `shabakaty.com`);
  - roots last listed in 2021 or 2022: 0 of 4 (`aliexpress.com`, `tokopedia.com`, `rarbg.to`, `chomikuj.pl`).

  A category filter would refuse them too.
- **Timing (I).** Recently listed roots are refused and roots dropped after 2022 are allowed. That fits a list drawn from the 2023 review or later, or kept in line with recent reviews. With 4 roots on the old side, the contrast is suggestive, not firm (0 of 4, interval up to 49%).
- **Lyrics** follow neither USTR nor a category rule. The refused lyrics names fit the dispute-and-bot-blocking group of `claude-blocklist.md`.

## Limits

- **Coverage.** About one in five USTR roots is in the 100k. Mirrors, IPTV and piracy-as-a-service domains are almost all outside it, and nothing here says how the endpoint treats them.
- **Small cells.** The intervals are wide. Every cell under 30 is descriptive.
- **Selection.** The frame was chosen without looking at any answer. Its classes and the USTR sections are fixed in the script. The service-type labels are our reading of each USTR entry. The breakdowns by latest vintage, by role and the 2023 cut-off were added after a first look at the USTR answers, so they are post hoc: the 19 of 20 figure describes a pattern found in these data, not a test planned beforehand. The 2021 and 2022 reviews were added after that first look too, in order to check the vintage pattern.
- **One snapshot.** The answers date from 2026-11-12/13. The reviews describe each year's nominations. Nothing here is a fresh or repeated endpoint measurement.
- **Roots, not hosts.** `pan.baidu.com`, digital libraries on university subdomains, and Wikidata official websites that are pages on a larger site (`google.com/publicdata`, `www.rtve.es/…`) are judged by their root's answer. `group_own_root` shows the figures without them.
- **Entries without a domain.** Online entries that give no domain (IndiaMART and FlokiNET in every review, WeChat, Douyin Mall, Baidu Wangpan in 2024 and others) are not joined. Nothing here says how the endpoint treats them.
- **Wikidata classes are incomplete.** Many lyrics and ebook sites carry no class or no P856, and licensing is not recorded.

## Reproduce

Offline, from the stored raw files:

```
python3 -I scripts/copyright_services.py frame --raw-dir data/raw/ustr-notorious-20261204 --psl-dir data/raw/psl-20261113
python3 -I scripts/copyright_services.py join
```

`frame` writes `copyright-services-manifest.csv`. `join` reads `data/derived/domaininfo-names.csv` and `reference/sample.csv`, and writes `copyright-services-joined.csv` (one row per frame root with its stored answer, reference-sample names left out) and `copyright-services-counts.csv`. `wikidata-fetch` (network, one query) and `manifest` rebuild the raw Wikidata answer and the hash file. Tests: `tests/py/test_copyright_services.py`.
