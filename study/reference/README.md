# Human-labelled reference sample

This is the ground truth for the audience rule's N and for every automated site-type method. It follows the maintainer's decision of 2026-11-15. Labels use `../labels.md` v1 (site type, news publisher, news scope, language) and `../audience-rule.md` (audience country).

## The sample (seed 20261124)

400 names plus a 50-name second look, drawn by `scripts/reference_sample.py draw`. The strata do not overlap:

| Stratum | Drawn | Of |
|---|---|---|
| refused (`can_fetch` false) | 150 | 1,692 |
| allowed, news-like | 100 | 5,025 |
| allowed, other: 4 rank bands x recognized/unrecognized, about 19 per cell | 150 | 93,283 |

- **News-like:** the probe's model-free signal (`../probe-20261113.md`): a Wikidata P31 news or media label, or a Curlie News path on a root listing. Rebuilt from the current Wikidata (dump run) and Curlie columns, it covers 6,101 names. The probe's exact-URL run had 6,088.
- **Recognized:** the name has a CrUX country list, a Wikidata root match or a Curlie root listing.
- **Weight:** a cell's population divided by the names drawn from it.
- **Second look:** 19 refused, 12 news-like and 19 other names.

The files:

- `sample.csv` and `sample.json`: the draw, its seed, the strata and the sha256 of every input.
  `sample.csv` lists each name's stratum, refused names first. **Do not open it until labelling is done.**
- `labelling-first.csv` and `labelling-second.csv`: what the labelling page reads, `order,name` only, in shuffled order.
- `labels-first.csv` and `labels-second.csv`: the two passes. `labels-second-blind.csv`: the second look exactly as labelled, before the rule fixes of 2026-12-05.
- `adjudication.csv` and `labels-final.csv`: the maintainer's decisions on the first/second disagreements, and the labels to analyse (below).
- `broadcasters.csv`: the TV and radio tag for names labelled editorial or entertainment (`name`, `broadcaster`, `source`, `unresolved`; no answer, stratum or `can_fetch`), written by `scripts/news_correction.py broadcasters` under the rule in `../news-correction.md`, "Broadcaster tag".

## Blinding

`can_fetch` is read only by `draw`. The labelling files hold no `can_fetch`, stratum, cell, weight or rank, and the server never reads `sample.csv`. The page shows the name, a screenshot and the stored homepage fetch, with no model answer and no Wikidata, Curlie or CrUX data. The second look is a separate pass that never shows first-pass labels.

`python3 -I scripts/reference_sample.py check` redraws from the stored seed and inputs. It fails unless all three files come out byte for byte and no labelling or labels file carries a forbidden column.

### Answers already in the docs (`answer-seen-in-docs.csv`)

**The labeller must not open `answer-seen-in-docs.csv`, or the hash list in `tests/py/test_doc_leaks.py`, until labelling is done.**

Some sample names are named in the study notes next to their `domain_info` answer, so whoever has read those notes may know it. `answer-seen-in-docs.csv` has one row per sample name, sorted by name: `name`, `answer_seen_in_docs` (1 or 0) and `docs`, the tracked `.md` files where it was seen. It carries no answer, stratum or `can_fetch`. On 2026-12-04, 44 of the 400 names are flagged, in 4 notes; most come from the family listings of `../owner-families-check.md`, whose `refused` column and `*` marker give the answer either way. `../owners-refused.md` names owner groups only and flags none.

A name is flagged when a tracked `.md` file names it on the same line as an answer word, below a refusal word (the next 3 lines, or the rest of that paragraph or list if it runs longer), on the line just above a refusal word in the same paragraph, or in a Markdown table whose header or the 3 lines above it carry a refusal word. The word lists are in `scripts/doc_leaks.py`. The detector does not check whether the stated answer is the name's true one and never reads the stratum: any sample name near an answer word is flagged. Only tracked `.md` files are scanned, not code, tests, data files or tracker comments.

```sh
python3 -I scripts/doc_leaks.py build    # rewrites answer-seen-in-docs.csv; prints counts only
python3 -I scripts/doc_leaks.py check    # fails if the docs now flag a name the file lacks
```

Flags are sticky: `build` keeps every name the stored file already flags, with its old paths, even after the note is reworded, since git history still holds the old text.

Any analysis that joins these labels to the answer reports its result twice: with all names, and without the flagged ones. `tests/py/test_doc_leaks.py` runs the same detector over every tracked `.md` file and fails on a flagged name outside its list of known hashes, printing the path, line and hash, never the name. A new slip fails the suite: reword the note, or, if it must stay, rebuild the file and add the hash.

## Homepages (`data/raw/reference-homepages-20261124/`, git keeps its `.sha256`)

`fetch` ran from the maintainer's machine. `fetch.jsonl` holds one GET per name, with no `Accept-Language` header, trying `https://name/`, then `https://www.name/`, then `http://name/`. It records the status, final URL, title, description, `html lang` and a text snippet. In the first fetch (2026-11-24), of 400 names, 241 answered 2xx, 71 gave 4xx or 5xx (often a bot check) and 88 failed (DNS, TLS, timeout), many of them infrastructure names with no homepage. `shots/` holds headless-Chrome screenshots: 302 names have one; 92 failed (mostly names that do not resolve) and 6 timed out. They are there for site type, publisher and audience. Chrome sends its own `Accept-Language`, and so does the live site you open with `Space`, so judge language from the fetch card (`html lang` and the page text), which was fetched without one (labels.md, Field 3). A failed fetch stays failed: `fetch` resumes past every stored name, including the failures, except for the DNS-filter refetch below.

**Re-fetch past the DNS filter (2026-12-05).** The fetching machine runs a DNS filter (NextDNS) that answers 0.0.0.0 for `.ru`, `.cn` and many ad and tracker names, so 31 of the 88 failures were the filter, not the site; the same filter hid those sites when opened with `Space`. `fetch` and `details` now resolve a host the local resolver sinkholes through 1.1.1.1 and record it under `public_dns`. `fetch --refetch-blocked` refetched those 31 names (one more name sinkholed locally is 127.0.0.1 in public DNS too, so it stays a real failure), appending new records with `refetch_of` (the latest record per name wins; `run.json` lists the names). 29 now answer and 2 still fail. The totals are now 264 answering 2xx, 77 with 4xx or 5xx and 59 failures; 328 names have a screenshot, 341 have details, and 187 pages have a translation (19 new: about 45k input and 33k output tokens, roughly $0.02). Labels for names whose page appeared were checked against it the same day.

**Details and translations (2026-11-24).** `details` fetched each working homepage again, with no `Accept-Language`, and kept its HTML in `pages/`. `details.jsonl` holds the headings, the navigation link texts and up to 4,000 characters of page text: 312 names answered, and the 88 failures were names with no homepage. `translate` (`uv run --with anthropic`, with an API key) sent the 168 pages that are not plainly English to Claude Haiku 5.5 at effort `low`. The prompt asks for a translation only, with no description or classification; the prompt, its sha256 and the schema are in `translate.json`. All 168 came back, about 459k input and 363k output tokens, roughly $0.23. The model never sees `can_fetch`. The page shows the English text with the original beside it, and a banner on the names with no homepage.

## Labelling

```sh
python3 -I scripts/reference_sample.py serve          # http://127.0.0.1:8765/
                                                      # second look: http://127.0.0.1:8765/?pass=second
```

Every change is one write to the server: the whole answer for that name, with a version stamp, sent so that closing the tab does not cancel it. The server keeps the answer in `drafts-<pass>.json` (gitignored). Whenever the answer is complete, it writes the label row in the same step, so the labels file always holds the latest complete answer, with no final keypress needed. It ignores any write older than the one it holds. Answers the server has not acknowledged are retried every few seconds, and a complete answer with no label row is sent again when the page loads. The server prints one line per changed label.

The language box is filled in from the page's own `html lang` when the fetch worked: a fact the page states about itself, which you confirm with `Enter` or overwrite. Site type, publisher and audience are never pre-filled. The decision of 2026-11-15 rules out model guesses, and Wikidata, Curlie and CrUX are the methods these labels will be compared against, so showing them would anchor the reference.

Each name is written to `labels-first.csv` (columns `*_human`) or `labels-second.csv` (`*_human2`) as soon as it is saved. Both files also carry `inspected_url`, `labelled_at` and `seconds`. Run the second look a few days after the first pass, or have someone else do it.

Shortcuts (the page lists them too):

| Step | Keys |
|---|---|
| Site type | `e` editorial, `r` reference, `c` community, `t` entertainment, `s` commerce, `o` corporate, `w` online_service, `i` infrastructure, `f` finance, `p` public_civic, `d` education_research, `x` adult, `g` gambling, `k` parked_spam; non-answers `u` unknown, `z` unavailable, `n` no_fit, `b` ambiguous |
| News publisher | `y` yes, `n` no, `u` unknown (scope is skipped unless yes) |
| News scope | `g` general, `l` local, `s` specialist, `u` unknown |
| Language | filled in from the page's `lang` when the fetch succeeded; otherwise type codes. Then `Enter`. `u` unknown, `x` zxx, `m` mul |
| Audience | 1 to 3 country codes (narrow); a region, optionally with up to 3 focus countries (`eg arab`, regional); `w` broad, optionally with focus countries; `u` or an empty `Enter` unknown. Spaces or commas. Definitions and the region list: `../audience-rule.md`, "Human reference label" |
| Evidence | optional sentence, then `Enter` saves and moves to the next unlabelled name |
| Anywhere | `Space` opens the live site, `←`/`→` previous or next name, `.` next unlabelled, `/` go to a number or name, `Backspace` back one field, `Shift+Enter` save now |

`unavailable` fills in publisher `unknown` and language `unknown` (labels.md, content methods), then jumps to audience; the server refuses any other combination. `no_fit` and `ambiguous` need evidence: what the site is, or both candidates. The page writes only to its own server, and only JSON from its own origin, so a site opened with `Space` cannot write labels.

## Agreement and final labels (2026-12-05)

Both passes are done, both by the maintainer: 400 first-pass names (2026-11-24 to 2026-12-05) and the 50-name second look (2026-12-05), blind to the first pass. `labelled_at` records a row's last save, and first-pass rows were re-saved during the corrections, so it does not date the first labelling of a name and gives no reliable gap between the passes. The second look was then checked against the written rules and 8 rows corrected (focus countries, audience, one language, one publisher, two site types); the version as labelled is kept in `labels-second-blind.csv`.

```sh
python3 -I scripts/reference_sample.py agree   # the table below, from the stored files
python3 -I scripts/reference_sample.py final   # rewrites labels-final.csv; check verifies it is current
```

| Field (50 names) | Blind second look | After the rule fixes |
|---|---|---|
| Site type | 86%, κ 0.81 | 90%, κ 0.86 |
| News publisher | 92%, κ 0.84 | 94%, κ 0.88 |
| News scope (20 names, publisher in both) | 100% | 100% |
| Language | 92%, κ 0.89 | 94%, κ 0.92 |
| Audience class | 88%, κ 0.74 | 90%, κ 0.78 |
| Audience, class, countries and region | 82%, κ 0.79 | 86%, κ 0.84 |
| Every field identical | 36 | 40 |

κ is Cohen's kappa. The blind column is the test-retest figure; the second column is inflated, since its fixes were made after the passes were compared. Audience is the least repeatable field, as the audience rule expected.

**Adjudication.** The maintainer settled the 10 remaining disagreements on 2026-12-05, one row each in `adjudication.csv` with the full final label and a `note` giving the reason (first pass, second pass, or neither). `labels-final.csv` is the first pass with those rows replaced, `*_final` columns and a `source` column (`first` or `adjudicated`). `final` refuses to write it while any disagreement lacks a row, or any final label fails the labelling page's validation. Analyses use `labels-final.csv`.

## Guidance settled during the first pass

These apply `../labels.md` v1 to cases it does not name; the page's definitions panel carries them too.

- **Professional societies, trade unions, associations** (ASME, IEEE): `public_civic`, unless the name is mainly a journal platform (`reference`) or a shop (`commerce`). Publisher `no`, unless the name is the society's own news outlet.
- **Sport:** sports news with its own recurring reporting is `editorial`, publisher `yes`, scope `specialist`. Clubs, leagues, live-score and streaming sites are `entertainment`, publisher `no`. Stats databases are `reference`, federations and governing bodies `public_civic`, betting and tips `gambling`, free fantasy leagues `online_service`, paid-entry fantasy for cash prizes `gambling` (labels.md Q7), sports shops `commerce`.
- **Localized directories** on an English site (`unsplash.com/de`): the language is the root's; `mul` only for a gateway with no main language.
- **Sport and gaming channels:** a TV channel's site whose homepage is its own news (`tycsports.com`, `rds.ca`) is `editorial`, publisher `yes`, scope `specialist`, like any sports or gaming news site (`dexerto.com`, `footmercato.net`).
- **Entertainment news:** celebrity, film and music sites with daily reporting of their own (`radaronline.com`, `cinemablend.com`, `vibe.com`) are publisher `yes`, scope `specialist`. Trailer, review and lifestyle sites (`firstshowing.net`, `vogue.es`) stay `no`.
- **Audience:** `narrow` unless the site has an explicit international layer (`../audience-rule.md`, "Narrow unless international"). Language is not one: a French site for France is `narrow fr`, not `regional francophone`. Country editions, local pricing or worldwide events are one (`linkedin.com`, `pluto.tv`, `tomorrowland.com`).
- **Infrastructure audience:** the audience of the service the name serves, when it can be identified (`twimg.com`, `t-msedge.net` broad; `usgovcloudapi.net` narrow us; `qhstatic.com` narrow cn); `unknown` when it cannot (`big1cloud.net`). The operator decides when the service does not: a Chinese or Russian company's backend for its home apps is `narrow cn` or `ru` (`wscdns.com`, `ks-cdn.com`, `yccdn.ru`), unless it is aimed abroad (`svr-algorix.com`, a Singapore ad exchange, is broad). `unknown` only after DNS, whois and certificate records name no operator. Settled after order 300; every infrastructure row was re-checked against it after order 400.
- **Adult audience:** `broad` by default: adult content travels across borders, and these sites often carry extra language or locale versions. A clear local marking overrides the default: content in a script or language tied to a place (Hindi, Arabic script, Thai), or a site plainly aimed at one country, gives the locale that fits it best, `narrow` to a country where one is plain, otherwise `regional` (`arab` for an Arabic-only site). This is an exception to "Narrow unless international": for adult sites, language can set the audience.
- **Focus countries on `broad`:** only where the site's content or offer centres on a country (`spinjeet365.com` in, `pluto.tv` us, `tomorrowland.com` be), never just for the company's home country (`nvidia.com`, `linkedin.com`). Settled after order 400; the rows that carried a home country only were cleared.
- **News scope of national papers:** a national paper based in one city (`sueddeutsche.de`, `blic.rs`, `iza.ne.jp`) is `general`; `local` is for papers covering a city or region (`haz.de`, `fnp.de`, `elcorreo.com`).
- **Redirects to a people-facing page** (`gota.net` to `gotanet.se`, `awin1.com` to `awin.com`) are labelled by the destination, as labels.md says, even when the name also serves machines.
