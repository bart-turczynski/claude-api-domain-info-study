# Label definitions, version 1

Approved by the maintainer on 2026-11-13.

Written before any name is labelled. Every labelling method (Haiku name-only, the human reference sample, content-based methods, external joins) uses these definitions and writes its own column. Nothing here combines methods; the combination rule is a separate document written before it runs.

Four fields are defined here: `site_type`, `news_publisher`, `news_scope` and `language`. Audience country (`audience-rule.md`) and origin country (`external-sources.md`, Wikidata P17/P495/P159) are separate fields and are not defined here.

> Eight boundary questions (**Q1 to Q8**) were put to the maintainer and decided on 2026-11-13; the decisions are in the text and listed at the end.

## Unit of labelling

The unit is the Tranco name (the registrable domain or listed host), not a page.

- Label what the name is mainly for: the service or content a person gets at the name's root, or for a name with no homepage, what its hosts do (APIs, tracking, CDN).
- **Country and language editions** (`espn.co.uk`, `cosmopolitan.fr`) are labelled as themselves, not as the parent brand's `.com`.
- **Multi-tenant platforms** (`blogspot.com`, `substack.com`, `wordpress.com`) are labelled as the platform (`community`), never as their tenants. A tenant can be a news outlet, but the name is not.
- **Redirects**: if the name redirects to another name of the same organisation, label the destination's function. If it redirects to another organisation (after an acquisition or a sale), label what it does now and note the redirect in the evidence.
- **Several functions**: pick the main one, the reason most visitors come to the name. Only when two are genuinely tied, apply the precedence in "Tie-breaks".
- Labels describe what the site does, not its quality, accuracy or politics.

## Field 1: `site_type`

One value per name per method. 14 functional categories plus four non-answers.

| Value | What it is | Include | Exclude (and where it goes) |
|---|---|---|---|
| `editorial` | Content produced or edited by the site's own staff or contributors for readers: news, magazines, trade press, review and guide sites, staff-written blogs | `nytimes.com`, `kotaku.com`, `paymentsdive.com`, `dpreview.com`, `babycentre.co.uk`, `cosmopolitan.fr` | Personal blogs on a platform (the platform is `community`); company blogs on the company's name (`corporate`); aggregators (`online_service`, Q4) |
| `reference` | Material people look things up in: encyclopedias, dictionaries, databases, documentation, scholarly journals and their publishers, digital libraries | `cervantesvirtual.com`, `aimspress.com`, `profightdb.com`, `amdm.ru`, `bible.com` | Wikis that anyone edits (`community`); software documentation on a vendor's own name (`corporate` or `online_service`, whichever is the name's main use) |
| `community` | Content mainly made by users: social networks, forums, Q&A, blog and video hosting, messaging, dating | `reddit.com`, `dev.to`, `collegeconfidential.com`, `eklablog.com`, `steamgifts.com` | A publisher with a comment section (`editorial`) |
| `entertainment` | Media to watch, play or follow for leisure: streaming video and audio, games and game publishers, sports teams and leagues, TV networks' entertainment sites, listings | `zee5.com`, `nbc.com`, `live365.com`, `zyngagames.com`, `clevelandbrowns.com`, `programme-tv.net` | Sports and gaming **news** sites (`editorial`, `news_publisher = yes`: `laola1.at`, `soccer365.com.ua`, `dsogaming.com`); betting (`gambling`) |
| `commerce` | Selling goods or services to consumers online: shops, marketplaces, travel and event booking, ticketing, classifieds, food delivery | `amazon.com`, `feverup.com`, `meglepetes.hu`, `11teamsports.com`, airline and hotel booking sites | A manufacturer's brochure site without a shop (`corporate`); banks and insurers (`finance`) |
| `corporate` | A company, brand or industrial organisation presenting itself, its products or its investor information, without selling online as its main function | `dsm.com`, `ssab.com`, `xylem.com`, `kennametal.com`, `tevapharm.com`, `skydio.com` | A company whose site **is** the product (a SaaS tool is `online_service`, a shop is `commerce`) |
| `online_service` | A tool or service people use on the site itself: SaaS and web apps, search engines, webmail, portals, AI tools, aggregators, maps and navigation apps, people search | `google.com`, `mail.ru`, `sudowrite.com`, `tensor.art`, `infotracer.com`, `fitday.com` | A service's machine endpoints with no human-facing page (`infrastructure`) |
| `infrastructure` | Names that serve machines rather than people: CDN, DNS, cloud and hosting endpoints, ad tech, trackers and analytics, APIs, device and app backends, update servers | `cloudflare.net`, `doubleclick.net`, `mixpanel.com`, `amazonaws.com`, `gstatic.com` | The same vendor's marketing site, if it is a different name (`corporate` or `online_service`) |
| `finance` | Banks, payments, brokers, crypto exchanges and wallets, insurers including statutory health insurers | `paypal.com`, `servus.ca`, `tk.de`, `binance.com` | Financial **news** (`editorial`, publisher by the news rule); price-comparison shops (`commerce`) |
| `public_civic` | Government at any level, public agencies, political parties, NGOs and charities, associations, sports federations, religious organisations | `gov.uk`, `die-linke.de`, `ffr.fr`, `adoptapet.com` | State-owned media (`editorial` or `entertainment` by function); public universities (`education_research`) |
| `education_research` | Universities, schools, school boards, research institutes, online course providers | `mit.edu`, `cbe.ab.ca`, `coursera.org` | Scholarly publishers (`reference`); education news (`editorial`) |
| `adult` | Sexual content as the main function | `pornhub.com`, `xvideos.com` | Dating (`community`); lingerie shops (`commerce`) |
| `gambling` | Sites that take bets (betting, casinos, lotteries, betting exchanges) or whose main purpose is sending visitors to them: tips and picks, odds comparison, bookmaker reviews and bonus listings | `betano.pe`, `jackpot.de`, `covers.com`, `actionnetwork.com`, `oddsportal.com` | Scores and results sites that also show odds (`entertainment`: `sofascore.com`, `flashscore.com`); racing and sports news with odds alongside (`editorial`, publisher by the news rule: `racingpost.com`) (**Q7**, decided) |
| `parked_spam` | Parked, for sale, empty placeholder, link farm, scam, or machine-generated filler pretending to be content | A name showing only a registrar's parking page or a "this domain is for sale" notice; a page of generated keyword links | A domain marketplace itself (`sedo.com`, `dan.com`: `commerce`); a real site that is down when checked (`unavailable`) |

Non-answers, kept distinct and never folded into a category:

| Value | Use it when |
|---|---|
| `unknown` | The method has no grounded evidence. A name-only method that does not recognise the name must answer `unknown`; guessing from the name's wording is not evidence. |
| `unavailable` | Content methods only: the name did not resolve, timed out, or returned an error or a block page when inspected. Record the date and the failure. |
| `no_fit` | The method knows the site, but none of the 14 categories describes its function. Say what it is in the evidence. |
| `ambiguous` | Human reference only: the two annotators and the adjudicator could not settle between two categories. Record both candidates. |

There is no `other`. In the pilot, about 12 of Haiku's 25 `other` answers were company sites, which now go to `corporate`; the rest spread over `online_service`, `finance`, `public_civic`, `education_research`, `editorial` and `unknown`. A recognised name that still fits nothing gets `no_fit` (below), a sign the categories need a change; it is reported for the next version of this document.

### Tie-breaks

Use only when two functions are genuinely equal, first match wins:

1. `parked_spam`, `adult`, `gambling`, when one of them is among the tied functions.
2. `infrastructure`, if the name has no page meant for people.
3. The function the organisation exists to provide (a broadcaster's news site is `editorial`; a bank's blog is still `finance`).

**Q1, decided: 14 categories**, not Codex's suggested "about 12" (which would merge `reference` into `editorial` and `education_research` into `public_civic`). Small categories can be pooled when reported; a merged label cannot be split without relabelling.

## Field 2: `news_publisher`

`yes`, `no` or `unknown`. Separate from `site_type` and recorded for every name, not only `editorial` ones.

### The rule

`news_publisher = yes` when **publishing recurring, edited coverage of current events for an outside audience is a main function of the name.** All three parts must hold:

- **Recurring:** new items on a regular schedule (daily, weekly), not occasional posts.
- **Edited:** written or reported by the outlet's own editorial team, under a responsible editor. Choosing, ranking or linking to other outlets' stories does not count (aggregators, link-curation sites such as `drudgereport.com`), nor does content only posted by users or generated by software.
- **Current events for an outside audience:** the outlet's own reporting (gathering facts, sources and quotes) on what is happening in the world, a place, a topic or an industry, for readers outside the organisation. Press releases about the organisation itself do not count.

Topic does not matter: general, local, sport, business, technology, trade and specialist news all count. Quality, slant and ownership do not matter either.

### Boundary cases

| Case | Answer | Notes |
|---|---|---|
| Newspapers and their sites, online-only news sites, news magazines | yes | `sandiegouniontribune.com`, `okdiario.com`, `tarnowiak.pl` |
| Wire services and news agencies, including state agencies | yes | `antaranews.com`, `reuters.com` |
| Broadcasters: the name carries their news output as a main function | yes | `wdr.de`, `sverigesradio.se`, `kstp.com`, `msnbc.com` |
| Broadcasters: the name is mainly entertainment or streaming | no | `nbc.com`, `metv.com`; the news arm on its own name (`nbcnews.com`) is yes |
| Trade press and specialist news (industry, sport, gaming, tech, cars) | yes | `paymentsdive.com`, `freightwaves.com`, `laola1.at`, `kotaku.com`; `news_scope = specialist` (**Q2**, decided) |
| Lifestyle, hobby and review magazines without current-events coverage as a main function | no | `cosmopolitan.fr`, `prima.co.uk`, `dpreview.com`, `mashed.com` (**Q3**, decided) |
| Aggregators: news assembled by software or by linking out, little original editing | no | `newsbreak.com`, `flipboard.com`, `feedly.com`, `smartnews.com`, `ground.news`, `drudgereport.com`; `site_type = online_service`; evidence includes the words "news aggregator" (**Q4**, decided). Google News is a host of `google.com`, not a name of its own |
| Portals with an edited news section among many services | no, unless news is the main function | `msn.com`, `yahoo.com`, `yahoo.co.jp`, `naver.com`, `dzen.ru`; `site_type = online_service`; evidence includes the words "news aggregator" (**Q4**, decided) |
| Staff-written blogs that report news regularly | yes | e.g. `techcrunch.com` |
| Personal blogs, opinion-only and analysis sites without news reporting | no | `project-syndicate.org`, `foreignaffairs.com`, `e-ir.info`, `circleid.com`, `stratechery.com`, `seekingalpha.com`; `site_type = editorial` (or `community` when users write most of it). The test is "does it report?", not "is it about current events?" (**Q5**, decided) |
| Blog and newsletter platforms | no | `substack.com`, `blogspot.com`; their tenants are out of scope |
| Corporate newsrooms, investor news, press releases | no | |
| Press-release distribution services | no | `prnewswire.com`, `businesswire.com`, `globenewswire.com`, `prweb.com`, `presseportal.de`, `einpresswire.com`: paid, unedited content; `site_type = online_service`; evidence includes the words "press-release distributor" (**Q6**, decided) |
| Government sites, official gazettes, ministries' news pages | no | State-owned outlets whose function is news (Antara, state broadcasters) are yes, by the rule |
| Academic news outlets written by academics and edited (The Conversation), student newspapers | yes | |
| University news pages, scholarly journals | no | |
| Fact-checking sites | yes | They report on current claims, edited and recurring |
| Machine-generated "news" sites with no evident editing | no | `site_type = parked_spam` |
| Financial data sites with an edited news desk as a main function | yes | otherwise no (`investing.com`-type sites are judged by which function dominates) |

### `news_scope`

Recorded only when `news_publisher = yes`; empty otherwise. One value:

| Value | What it is | Examples |
|---|---|---|
| `general` | Current events of all kinds, for a country or the world | `nytimes.com`, `euronews.com`, `okdiario.com`, `antaranews.com` |
| `local` | Current events of all kinds, for one city or region below country level | `tarnowiak.pl`, `brisbanetimes.com.au`, `kstp.com`, `hessenschau.de` |
| `specialist` | One topic, industry or interest (sport, business, technology, trade) | `paymentsdive.com`, `laola1.at`, `kotaku.com`, `crainscleveland.com` |
| `unknown` | The publisher is known but its scope is not | |

A general outlet with strong sections (a national daily with a sport desk) stays `general`; the value describes the outlet, not its sections. A regional business paper (`crainscleveland.com`) is `specialist`: topic wins over place.

### `unknown`

- A name-only method that does not recognise the name answers `unknown`, even when the name contains "news".
- A recognised name answers `yes` or `no`. Use `unknown` only when the method knows the site but not whether news is a main function, and say why in the evidence.
- There is no `not_applicable`: a recognised non-news site is `no`.
- Content methods: an `unavailable` site gets `news_publisher = unknown`, an empty `news_scope` and `language = unknown`.

## Field 3: `language`

The language or languages of the name's main content.

- **Codes:** BCP 47 language subtag (ISO 639-1 where one exists, else ISO 639-3), with a script subtag only where the script changes the audience: `zh-Hans`, `zh-Hant`, `sr-Cyrl`, `sr-Latn`. No region subtags (`pt`, not `pt-BR`); region is the audience field's job.
- **Several languages:** up to three, most prominent first, separated by `;`. A site in many languages with no main one is `mul`.
- **No language content:** `zxx` (ISO 639-2 "no linguistic content") for `infrastructure` names with nothing to read.
- **`unknown`:** the method has no grounded evidence. A name-only method that does not recognise the name answers `unknown`. The TLD and the name's wording are **not** evidence for this field (**Q8**, decided).
- **`tld_language_hint`:** a separate derived column, made by a fixed rule and never by a model, so it can be compared with the other methods and not mixed into them. The suffix comes from `rurl::get_tld()` (the public suffix, so `co.uk` and `com.au` come out whole); its last label, when it is a country code, maps to that country's main language through a committed lookup table. Generic suffixes (`com`, `net`, `org`) give `unknown`. How multilingual countries (`ch`, `be`, `ca`, `in`) and repurposed codes (`io`, `tv`, `co`, `me`) are handled is set in that table before it runs. The name's wording is not used.
- **Content methods:** record the language served with no `Accept-Language` header, from a fixed inspection location, and store the location and date with the label. A homepage that changes language by visitor location reflects the inspector, not the site.

## Evidence and recording

- One column per method and field: `site_type_<method>`, `news_publisher_<method>`, `news_scope_<method>`, `language_<method>`, plus `evidence_<method>` (one short sentence or the URL and date inspected).
- External sources (Wikidata, Curlie) are evidence. They are not labels in this scheme until a written crosswalk maps them, and the maps below are many-to-many.
- Human reference labels: two independent annotators, blind to `can_fetch`, disagreements adjudicated, unresolved cases kept as `ambiguous` (site type) or `unknown`.

## Crosswalks (evidence only)

### Wikidata P31 (instance of)

Selected P31 classes on the 29,405 matched names, chosen for their site-type signal; the commonest classes are all included (counts from `data/derived/wikidata-facts.csv`, a name counted once per class). Classes left out include `human` (384), `brand` (346) and `retail chain` (340).

| P31 class | Names | Points to |
|---|---|---|
| business, enterprise, public company, company | 7,447; 2,171; 2,097; 828 | no signal on its own: `corporate`, `commerce`, `finance`, `online_service` |
| website | 3,605 | no signal on its own |
| organization | 1,787 | no signal on its own |
| nonprofit organization, charitable organization | 1,370; 218 | `public_civic` |
| newspaper, daily newspaper, online newspaper, news website | 1,177; 600; 506; 406 | `editorial`, publisher likely yes |
| news agency | 150 | `editorial`, publisher yes |
| television station | 636 | `editorial` or `entertainment` by the broadcaster rule |
| magazine, periodical | 687; 421 | `editorial`, publisher by Q2/Q3 |
| university, public university, private university | 1,074; 680; 217 | `education_research` |
| open-access publisher, publishing house | 730; 397 | `reference` for scholarly publishers; a book publisher's site is `commerce` if it sells online, else `corporate` (not a news publisher either way) |
| government agency | 485 | `public_civic` |
| software, free software, mobile app | 449; 365; 365 | `online_service` or `corporate` |
| bank | 304 | `finance` |
| social networking service | 169 | `community` |

A name with several items or classes (Wikidata lists, products, cities) is evidence for a human or a rule to judge, not a label.

### Curlie top-level categories

The paths are the `cl_cats` column of `data/derived/curlie-columns.csv` (`external-sources.md`, "Curlie"). Curlie is a topic directory, not a function scheme, so most branches point to more than one category:

| Curlie | Points to |
|---|---|
| News | `editorial`, publisher likely yes |
| Shopping | `commerce` |
| Business | `corporate` mostly; also `finance`, `commerce` |
| Computers | `online_service`, `infrastructure`, `corporate` (no single answer) |
| Games | `entertainment` |
| Sports | `entertainment` (teams, leagues), `editorial` (sports news), `public_civic` (federations) |
| Reference | `reference`, `education_research` |
| Science | `education_research`, `reference` |
| Society | `public_civic`, `community` |
| Arts, Health, Home, Kids and Teens, Recreation | no single answer; judged per name |
| Regional, World | no site-type signal: use the subcategory; World gives a language hint |
| Adult | `adult` |

### Pilot categories

The pilot's Haiku categories map one to one except: `news_publisher` and `other_editorial_reference` split into `editorial`, `reference` and `community`, with publisher now a separate field; `tech_infrastructure` splits into `infrastructure` and `online_service`; `search_portal` goes to `online_service`; `gov_edu_nonprofit` splits into `public_civic` and `education_research`; `entertainment_media` keeps teams, leagues, streaming and games, but sports and gaming news go to `editorial` and federations to `public_civic`; `other` goes to `corporate` for about half its names, the rest elsewhere or `no_fit`. The pilot answers are not relabelled; they stay as they were.

## Decisions (2026-11-13)

- **Q1.** 14 categories, or merge `reference` into `editorial` and `education_research` into `public_civic` (12)? **Decided: 14.**
- **Q2.** Trade press and specialist news (industry, sport, gaming, tech, cars) count as news publishers? **Decided: yes, with a `news_scope` field (`general`, `local`, `specialist`) so a general-news view can be separated.**
- **Q3.** Lifestyle, hobby and review magazines are `editorial` but not news publishers? **Decided: not publishers; they stay `editorial` and can be grouped with publishers at reporting time.**
- **Q4.** Aggregators and multi-service portals (`msn.com`, `naver.com`, Google News) are not news publishers? **Decided: not publishers, unless news is the portal's main function; `online_service`, with "news aggregator" in the evidence so they can be found.**
- **Q5.** Opinion and analysis sites without news reporting are not news publishers? **Decided: not publishers.**
- **Q6.** Press-release distributors are not news publishers? **Decided: not publishers; `online_service`, with "press-release distributor" in the evidence.**
- **Q7.** Where does `gambling` end? **Decided: a site that takes bets, or whose main purpose is sending visitors to betting sites (tips, picks, odds comparison, bookmaker reviews). Scores sites that show odds stay `entertainment`; racing and sports news stays `editorial`.**
- **Q8.** TLD and name wording are not evidence for `language` and go to a separate `tld_language_hint` column? **Decided: separate column, built from `rurl::get_tld()` and a country-to-language table; name wording not used.** This changes the pilot prompt, which allowed a language "if the name itself clearly shows it".

## Reporting groups

Added 2026-12-05. A reporting rule over the v1 labels above, not a change to them: no label is edited, and each group is read off `site_type`, `news_publisher` and `news_scope` plus one derived tag. It gives the study one written vocabulary for "news" and "media".

The umbrella group **news and media** has three parts; every other name is **other**:

| Group | Rule | Notes |
|---|---|---|
| **news publishers** | `news_publisher = yes`, whatever the site type | Split by `news_scope`: general, local, specialist, and unknown (a publisher whose scope is unknown or empty). Sport and celebrity or entertainment news with their own recurring reporting are publishers inside specialist (Q2; `reference/README.md`, "Guidance settled during the first pass"). |
| **broadcasters** | TV and radio: the broadcaster tag is 1 (`news-correction.md`, "Broadcaster tag") and `news_publisher = no` | The tag is set only on names whose `site_type` is `editorial` or `entertainment`. |
| **magazines** | `site_type = editorial`, `news_publisher = no`, and not a broadcaster | Lifestyle, hobby and review magazines and other staff-written sites without current-events reporting as a main function (Q3). |
| **other** | everything else | Including every name whose `news_publisher` is `unknown` (below). |

**Precedence**, first match wins: news publisher, then broadcaster, then magazine, then other. A broadcaster whose name carries its own news output as a main function is a news publisher (Field 2, "Broadcasters"), so it counts as a news publisher and not as a broadcaster; analyses keep a count of these publisher-broadcasters beside the groups, so the TV and radio share of news is visible.

**Unknown labels.** A name whose `news_publisher` is `unknown` goes to other in the estimate and is counted as such. An analysis with intervals treats it as unsettled: it may be a publisher (any scope), belong to the group its site type gives, or stay other, so it counts towards each of those groups at the upper limit and towards none of them at the lower. The same holds for a site type of `unknown`, `unavailable` or `ambiguous`, which may hide a broadcaster or a magazine.

The groups are a reporting convention for this paper: a finer split of media (TV news against TV entertainment, trade press against celebrity news) belongs to a separate study.
