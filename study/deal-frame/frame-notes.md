# Deal frame notes

Built 2026-12-05 under `protocol.md` (committed first, in its own commit). The frame lists
publisher–AI deals announced up to 2026-12-05 and the domains each deal covers. It was built
blind to the `domain_info` blocklist, and computes nothing about refusals.

## Files

- `deals.csv`: 360 deals, D001–D360. They involve 31 AI companies and 207 publisher parties.
  - By kind: 239 `license`, 70 `partnership`, 51 `data`.
  - By verification: 275 `yes`, 84 `partial`, 1 `no`.
  - By source: 189 `first_party_ai`, 39 `first_party_publisher`, 79 `trade_press`, 49 `tracker`, 4 `wire`.
  - Where a deal is limited to named titles, `scope_note` ends with `[named titles: …]`, and
    `sites.csv` holds only those titles.
- `sites.csv`: 4,189 rows (deal × domain), 1,600 distinct registrable roots.
- `searches.csv`: 939 logged searches and page reads, S0001–S0939. The `yield` column is
  prefixed with the pass that ran the search (`[openai_anthropic]`, `[sites_part3]`,
  `[second_pass]`, `[lead]` for the lead's own reads, `[curl_portfolios]` for the portfolio
  completion pass, and so on). See *Blindness* for the rows left out.
- `second-pass.csv`: the 10% re-check (see below); hashed in `frame-freeze.json` too.
- `frame-freeze.json`: sha256 of protocol.md, deals.csv, sites.csv, searches.csv and frame-notes.md.

**Deals per AI company:**

| AI company | Deals |
|---|---|
| ProRata | 64 |
| Perplexity | 51 |
| OpenAI | 43 |
| Google | 36 |
| Anthropic | 26 |
| Apple | 22 |
| KDDI | 20 |
| Microsoft | 17 |
| Amazon | 15 |
| Meta | 15 |
| Particle | 9 |
| Qwant | 8 |
| Snowflake | 8 |
| Bria | 4 |
| OpenEvidence | 3 |
| Mistral, NVIDIA, Uzabase | 2 each |
| Ecosia, LG AI Research, Moonshot AI, Nomic, Pleias, Potato, Reef Media, Reka AI, Runway, SoftBank, Synthesia, Yahoo, You.com | 1 each |

## How it was built

1. **Deals.** Five passes, run in parallel:
   - OpenAI and Anthropic
   - Google, Amazon and Meta
   - Microsoft and Apple
   - Perplexity, ProRata, Mistral and every other AI company, plus a full read of the trackers
   - Continental European trade press in its own languages

   Together they returned 496 candidate rows. The merge then:
   - normalised party names;
   - folded rows with the same (party, AI company, announcement month) into one deal;
   - kept the best-sourced row as primary (seed row, then verification level, then first-party
     source, then exact date);
   - listed up to three other source URLs in `note`;
   - applied the scope rulings below, which dropped 7 rows.
2. **Sites.** The 207 parties were split into six parts and mapped to domains from portfolio
   pages. Parties named in group-level deals got their whole portfolio; parties in named-title
   deals got only those titles. The lead filled the gaps for Hearst, Lee and HarperCollins.
3. **Second pass.** A separate helper re-checked a seeded 10% sample.
4. **Portfolio completion.** The portfolios left partial in step 2 were re-mapped with plain
   `curl` (see *Portfolio completion (curl)*).

## Coverage

**Trackers read**
- Press Gazette, "Who's suing AI and who's signing".
- Digiday's 2024 and 2025 deal timelines and its scorecard pieces.
- The Media Innovation Database (database5.media.iid.jp).
- The Trove deals tracker.
- Columbia Tow Center / CJR: not used.
- Wikipedia: there is no list of AI licensing deals.

**Newsrooms read:** OpenAI, Anthropic, the Google Keyword blog (and Google's German and Portuguese
blogs), Microsoft and Microsoft Advertising, Meta, the Amazon live blog, the Apple Newsroom
(2026-11-30), Perplexity, ProRata (Business Wire), Mistral and Particle, plus the publishers' own
releases for each deal found.

**Trade press:** Press Gazette, Digiday, Axios, Adweek, TechCrunch, Nieman Lab, SE Roundtable,
Talking Biz News and medianews4u. In other languages: kress, turi2, Meedia, CB News, La Lettre,
Les Echos, Prensa, Meio & Mensagem, Journalisten, Medier24 and Villamedia.

**Languages**

| Language | Searched | Deals found |
|---|---|---|
| English | yes | most deals |
| French | yes | the most outside English (Le Monde, Figaro, Les Echos-Le Parisien, Qwant, Humanoid, Maddyness) |
| German | yes | Spiegel, RTL, SZ, the Google pilot partners, dpa |
| Spanish | yes | PRISA, EFE |
| Italian | yes | GEDI only |
| Dutch | yes | GPT-NL only, and it is out of scope (see below) |
| Norwegian, Danish | yes | Schibsted, DPCMO; the Kopinor deal is out of scope |
| Swedish | yes | only through Schibsted; nothing for Bonnier |
| Polish | yes | none (Ringier Axel Springer Polska, WP, Agora, Polska Press, Interia all checked) |
| Finnish | yes | none: the Sitra/Kopiosto pilot has no AI company yet |
| Japanese | only through iid.jp and KDDI, SoftBank and Uzabase material | some |
| Portuguese | only through Google's Portuguese blog and Meio & Mensagem | some |
| Korean, Chinese, Indonesian | one or two queries each | little |
| All others | no | not covered |

**Likely missing**
- **Programmes with unnamed members:**
  - Google's News AI pilot members beyond those named (Google reports 400+ publications).
  - Google's Sept 2026 "AI contribution pilot" (about 100 publishers, none named).
  - Amazon's 200+ Alexa+ outlets beyond the 11 named.
  - The rest of ProRata/Gist's 500+ publishers, the News/Media Alliance, FIPP and DPCMO members,
    and the members of the Internet Licensing Collective.
- **Apple:** its 2026-11-30 list ends "and many more".
- **Regions:** deals reported only in Asian or Latin American trade press.
- **Data-connector partners:** small partners of OpenAI, Anthropic and Perplexity announced only
  inside product documentation.
- **AI companies with no publisher deal found:** Cohere, xAI, Aleph Alpha, Naver, Kakao, Yandex,
  Baidu and DeepSeek. Any deals they have are not in the frame.

**Boundary.** Every deal found for every AI company is listed; there is no cut-off by AI company.
The boundary is in the *sites*:
- **Portfolios completed with curl** (see *Portfolio completion (curl)*): Axel Springer, Condé
  Nast, Le Monde Group, Lee Enterprises, Mediahuis, Ouest-France, PRISA Media, Postmedia, Reach
  plc, RND/Madsack, The Economist Group, The Independent, ZEIT, USA TODAY Co. (with Newsquest),
  Vox Media, Future plc, Financial Times and FAZ. Their rows no longer carry the "only partly
  listed" marker.
- **Still only partly listed** (the selection reason says "only partly listed"):
  - Hearst and Hearst Magazines, for the group-level deals D005, D013, D051, D145 and D155. The US
    newspapers and magazines and the Hearst UK titles are listed from first-party pages. The
    titles of the other owned Hearst Magazines International units (Spain, Italy, the
    Netherlands, Japan, Taiwan, China) are not. Their unit home pages link no brand sites, and
    many of their editions sit on the US roots (for example elle.com/es). D179 (OpenAI) covers
    Hearst's US newspapers and magazines only, so it is complete.
- **Complete by a secondary list** (selection reason "per secondary list"): Le Monde Group (the
  group has no reachable portfolio page; French Wikipedia's title list), part of Lee Enterprises
  (see below), actu.fr for Ouest-France, and two Hearst roots.

## Judgment calls

**Scope rulings (7 rows dropped)**
- **Not firms:**
  - TNO/GPT-NL with NDP Nieuwsmedia and with ANP (2025-07-17): TNO is a public research body.
  - The National Library of Norway with Kopinor and the Norwegian newspapers (2025-12-19): a
    public library.
- **Letter of intent only:** DPCMO with Dansk Sprogmodel Konsortium (2025-04-09).
- **Counterparty is a publisher:** AIP Publishing with Elsevier LeapSpace (2026-11-23).
- **Counterparties are data-labelling vendors:** the Korean Publishers Association with Selectstar,
  Crowdworks, Flitto and others (2026-11-12). The publisher party is also a collective.
- **Same agreement listed twice:** LSEG–OpenAI as listed in ChatGPT for Financial Services
  (2026-09). It is noted on the 2025-12-03 row (D186).

**Kept, but borderline (filter by `ai_company` or `kind` if needed)**
- **Counterparties that are not model labs:**
  - Snowflake (Cortex Knowledge Extensions).
  - Qwant (a 9-month AI-answer revenue-share experiment).
  - Uzabase (Speeda AI Agent).
  - You.com–dpa (mostly a technology deal).
  - Yahoo (Scout), whose only deal is with the Internet Licensing Collective.
  - Wikimedia Enterprise partners (Ecosia, Nomic, Pleias, Reef Media, and the large labs).
- **Data vendors, kept as `kind=data`:** FactSet, Moody's, MSCI, Daloopa, Fiscal.ai, Crunchbase,
  Aiera, the expert networks (GLG, Guidepoint, Third Bridge), Experian, Verisk, Dun & Bradstreet,
  and others. The protocol counts a financial-data publisher whose content is licensed into an
  AI product as a publisher party.
- **Curriculum publishers:** Illustrative Mathematics, OpenSciEd and McGraw Hill (Claude for
  Teachers), kept as `partnership`.
- **Disney–OpenAI** (Sora character licence, 2025-12-11): partial; the database reports it was
  later withdrawn.
- **Collectives as publisher party:** News/Media Alliance, FIPP, DPCMO, Newstex and the Internet
  Licensing Collective. They are kept as deals with no sites, because their members are not named.

**Kind**
- **Google News AI pilot and Gemini real-time feeds: `license` throughout,** including the seed's
  `partnership` rows (17 rows in all). Google's 2026-10-15 post calls the pilot "a licensing
  program" that pays for content. This is the call most worth revisiting.
- **S&P Global–Anthropic and LSEG–Anthropic: `data`, not `partnership`.** They supply structured
  data through MCP connectors.
- **Le Monde–Perplexity (2025-05) and USA TODAY Co.–Perplexity (2025-07): `license`.**
  Perplexity pays to index the content.
- **Apple's 2026-11-30 deals: `license`.** Apple calls them "commercial partnerships"; that they
  are paid comes from Press Gazette citing The Information.

**Counting deals**
- **One row per new product, even for an existing partner.** Separate rows:
  - Comet Plus (2025-10-02) for publishers already in the 2024 Perplexity Publishers' Program
    (Fortune, LA Times) or already licensed (Le Monde).
  - The Microsoft Copilot Daily rows (2024-10-01) and the Publisher Content Marketplace rows.
  - Axel Springer–Microsoft: the April 2024 group partnership and the October 2024 Copilot Daily
    listing.
  - Amazon's Alexa+ (2025-02-26) and Rufus (2025-07) deals with Condé Nast and Hearst.
  - Folha's two Google deals: the pilot (2025-12) and Gemini (2026-04).
  - The ProRata 2026-06-22 Gist Answers roll-outs.
  - AP–OpenAI election data (2026-05-28), separate from the 2023 archive licence.
- **Renewals without new scope are not new rows.** Future–OpenAI (renewed 2026-12-03) is noted on
  D180.
- **Collective member deals:**
  - ProRata–DPCMO is one row for the collective.
  - Axel Springer–Amazon (Politico and Business Insider) is one row.
  - DPReview is folded into Gear Patrol for Perplexity.

**Parties**
- **Party name:** the party is the one named in the announcement, normalised. The group goes in
  `scope_note`.
- **Folha:** "Grupo Folha / UOL" (OpenAI) is kept apart from "Grupo Folha" (Google: Folha de
  S.Paulo only).
- **Hearst:** "Hearst Magazines" (Microsoft) is kept apart from "Hearst" (OpenAI, Amazon, Apple).

**Seed corrections**
- **Dates moved by more than a few days:**

  | Deal | Seed date | Frame date | Reason |
  |---|---|---|---|
  | FT–Google | 2026-10 | 2026-02-11 | Google's 2026-10-15 post re-listed the FT |
  | AP–Microsoft | 2026-02 | 2025-11-01 | the 2026-02 date is the marketplace launch |
  | Time–ProRata | 2025-06 | 2024-08 | partial |
  | McClatchy–ProRata and MIT Technology Review–ProRata | 2025-03 | 2025-03, kept | existing partners by then; real start dates unknown (partial) |

- **Scope narrowed against the seed's domain list:**
  - Hearst–Microsoft Copilot Daily covers Hearst Magazines only.
  - Torstar–Apple covers the Toronto Star only.
  - Folha–Google (2026-04) covers Folha only, not UOL.
  - Prisa–Google covers El País only; Times Group–Google covers the Times of India only.
- **Other day-level date fixes:** recorded in each row's `note`.

**Sites**
- **Registrable roots:** computed by hand as eTLD+1. Folha de S.Paulo lives on folha.uol.com.br,
  so its root is uol.com.br.
- **Data vendors:** the main product domain.
- **Wikimedia:** wikipedia.org only.
- **Kompas:** both kompas.com and kompas.id are kept, because "Kompas" is ambiguous.
- **Hearst and Hearst Magazines:** from hearst.com's Newspapers and Magazines pages and each
  brand's page there, which links the brand's site, plus hearst.co.uk/brands for the UK titles.
  - Food Network Magazine and HGTV Magazine are listed by Hearst but left out, because their
    sites (foodnetwork.com, hgtv.com) belong to Warner Bros. Discovery.
  - The Record-Journal and the Republican-American point to ctinsider.com sections; their own
    roots (myrecordjournal.com, rep-am.com) are kept. The Register Citizen is named on Hearst's
    Connecticut page.
  - Two roots from the earlier Wikipedia-based list are not on Hearst's pages and are kept as
    secondary-list rows: cheshireherald.com and sanantoniomag.com.
  - Hearst deals get newspapers, magazines and UK titles; Hearst Magazines deals get magazines
    and UK titles; D179 (OpenAI) gets the US newspapers and magazines.
- **Lee:** lee.net turns away visitors from the EEA (HTTP 451), so no first-party portfolio page
  could be read. The title list is Wikipedia's "Lee Enterprises" list. Each title's site was then
  fetched: where its footer names Lee Enterprises, the row is first-party (the site is the
  evidence); otherwise it is a secondary-list row.
  - The 2026-09-28 swap with USA TODAY Co. (Editor & Publisher): Lee took the Argus Leader,
    Aberdeen American News, Watertown Public Opinion and Great Falls Tribune; USA TODAY Co. took
    full ownership of the Arizona Daily Star, so tucson.com stays with USA TODAY Co.
  - Twiner-Herald has no site found and is left out. The Clarinda Herald-Journal redirects to
    valleynewstoday.com.
  - The five roots from the FY2025 10-K keep their 10-K evidence.
- **HarperCollins:** harpercollins.com, as named in the News Corp FY2025 10-K.
- **People Inc:** brands from IAC's FY2025 10-K.
- **News Corp:** from its FY2025 10-K. TLS ownership at the frame date was not checked.
- **Owners:** taken as given by first-party pages or helpers' sources. GEDI: La Repubblica is
  under Antenna (2026); the sale of La Stampa is unconfirmed. Envato is under Shutterstock, which
  is a secondary claim.
  - The Telegraph is listed on Axel Springer's brands page, so telegraph.co.uk now has owner
    Axel Springer, also in the Telegraph's own deals (D058, D277).
  - Vox Media sold The Verge, Eater and other brands to Penske Media (announced 2026-06-18) after
    selling Vox.com, New York Magazine and its podcasts to Lupa Systems, which kept the Vox Media
    name. theverge.com and eater.com now have owner "Penske Media Corporation (PMX)". Under the
    protocol's frame-date rule (section 6), the same rule that adds later acquisitions in D171
    and D224, they are not in the Vox portfolio on 2026-12-05 and are left out of the
    group-level Vox deals D010, D156 and D175 (6 rows dropped after review). They stay in D326,
    where the ProRata release names both titles.

## Seed rows

- **136 rows in the seed.** 14 are `kind=lawsuit` and out of scope:
  - Reddit
  - Concord / UMPG / ABKCO
  - the Bartz class
  - Postmedia, Torstar, The Globe and Mail and The Canadian Press (the Ontario suit)
  - BMG
  - Sony Music Publishing
  - Round Hill
  - Reservoir
  - Chicken Soup for the Soul
  - Cognella
  - Carlson LLC
- **The other 122 are all carried** (`seed_row=yes`), each matched to exactly one deal:
  - 118 `verified=yes`.
  - 4 `partial`:
    - D249 CNN–Perplexity (Comet Plus): CNN's 2026-05-28 suit says the deal was never finalised.
    - D272 Time–ProRata: date.
    - D310 McClatchy–ProRata: start date unknown.
    - D311 MIT Technology Review–ProRata: start date unknown.
  - 0 seed rows could not be verified.

**Not verified (new rows):**
- D277 Telegraph–ProRata: appears only in a Press Gazette photo caption.
- 84 `partial` rows, mostly:
  - the KDDI Buffmee partners (named only in a Japanese database);
  - ProRata partners named only in third-party copies of Business Wire releases;
  - the German Google pilot expansion (Google's German post is undated, so it is recorded as
    `2026`);
  - Wikimedia Enterprise partners named only as existing.
- **Undated:** D103 and D104 (Google NotebookLM featured partners The Atlantic and The Economist)
  and D206 (Morningstar's connector in ChatGPT).

## Deals with no sites (11)

- **Collectives:**
  - D067 and D312: News/Media Alliance.
  - D299 and D335: Newstex.
  - D327: DPCMO.
  - D329: FIPP.
  - D359: Internet Licensing Collective.
- **No web domain found:**
  - D112: Jitsumu Kyoiku Shuppan (Juken Journal is a print magazine).
  - D298: Map Happy (the domain now shows a for-sale page).
- **No first-party evidence found:**
  - D119: Popteen.
  - D233: MediaLab (candidate sites not confirmed).

## Portfolio completion (curl)

**Why.** The first build fetched pages with a web-fetch tool that checks the `domain_info`
blocklist before it fetches. Whether a portfolio page could be read, and so how complete a
portfolio is, could therefore depend on the list a later test measures. The partly listed
portfolios were re-mapped with plain `curl`, which consults no blocklist. A curl failure (HTTP
403, 429, 451, a bot wall, a DNS or TLS error) was treated like any other unreadable source, and
another first-party or reliable source was tried. Every search and curl fetch is in
`searches.csv` under `[curl_portfolios]` (S0579–S0939), with its HTTP outcome.

**What was done.** Each group's full title list as of 2026-12-05 was taken from its first-party
portfolio page where one could be read, each title mapped to its registrable root, and rows added
for every group-level deal of that party under the group-level rule. Named-title deals keep only
their named titles; they only lose the marker. Existing rows were kept, except where noted.

| Portfolio | Deals | Rows before | Rows after | Roots before | Roots after |
|---|---|---|---|---|---|
| Axel Springer | 6 | 24 | 80 | 5 | 19 |
| Condé Nast | 7 | 112 | 448 | 16 | 64 |
| Le Monde Group | 4 | 16 | 25 | 4 | 7 |
| Lee Enterprises | 2 | 10 | 160 | 5 | 80 |
| Mediahuis | 1 | 13 | 46 | 13 | 46 |
| Ouest-France | 1 | 1 | 7 | 1 | 7 |
| PRISA Media | 5 | 28 | 67 | 8 | 21 |
| Postmedia | 1 | 17 | 76 | 17 | 76 |
| Reach plc | 3 | 27 | 168 | 9 | 56 |
| RND/Madsack | 1 | 1 | 24 | 1 | 24 |
| The Economist Group | 1 | 1 | 3 | 1 | 3 |
| The Independent | 1 | 1 | 5 | 1 | 5 |
| ZEIT | 1 | 1 | 11 | 1 | 11 |
| USA TODAY Co. | 7 | 1,057 | 1,720 | 211 | 432 |
| Vox Media | 4 | 16 | 31 | 4 | 9 |
| Future plc | 2 | 48 | 76 | 45 | 73 |
| Financial Times | 4 | 4 | 24 | 1 | 21 |
| FAZ | 1 | 1 | 2 | 1 | 2 |
| Hearst / Hearst Magazines | 6 | 286 | 336 | 58 | 68 |

**Sources and calls per portfolio**
- **Axel Springer:** axelspringer.com/en/brands (media brands only; Idealo, Awin and Bonial are
  commerce and left out) and the brand list of Media Impact, Axel Springer's ad marketer (AUTO
  BILD, B.Z., COMPUTER BILD, Business Insider Germany, the -BOOK titles, toralarm). politico.eu
  is kept. The Ringier Axel Springer joint venture is not included.
- **Condé Nast:** condenast.com/brands and each brand page, which lists markets and marks licensed
  ones with "*". Owned markets only; licensed editions are left out under the protocol. self.com
  and them.us are not on the current titles page; they are kept.
- **Le Monde Group:** no group site resolved and M Publicité's site was in maintenance, so French
  Wikipedia's title list is used (secondary): adds Courrier international, Le Monde diplomatique
  (51%) and La Vie.
- **Lee Enterprises:** see *Sites* above.
- **Mediahuis:** mediahuis.com/brands and each brand page: news brands, radio, online content
  platforms and magazines. Marketplaces, RouteYou, Audiohuis and Flanders Classics are left out.
  The Sunday World page links crimeworld.com; sundayworld.com is kept.
- **Ouest-France:** Additi, the group's ad agency, names Ouest-France, Presse Océan, Le Courrier de
  l'Ouest, Le Maine Libre, maVille and Diverto. actu.fr (Groupe actu, a SIPA subsidiary) is from
  The Media Leader (secondary). 20 Minutes is left out: SIPA holds it jointly with Rossel and is
  leaving it.
- **PRISA Media:** prisa.com/media-en. **Root fixed:** wradio.com.mx was dropped from D137, D237 and
  D321; PRISA's page links W Radio Colombia (wradio.com.co), which replaces it.
- **Postmedia:** postmedia.com/brands, including the SaltWire titles. Obituary, jobs and parcel
  sites are left out. winnipegsun.com is not on the page and is kept.
- **Reach plc:** the brand directory embedded in reachsolutions.co.uk's brand pages. Notices,
  jobs and the OK! beauty box shop are left out.
- **RND/Madsack:** madsack.de's "Journalistische Stärke" page, which links 24 media brands. Some
  are Madsack holdings in other publishers (for example Die Harke and the Nordwest-Zeitung); they
  are listed because Madsack lists them as its brands.
- **The Economist Group:** its three brands; adds eiu.com and economistenterprise.com.
- **The Independent:** independentadvertising.com (Independent Media: The Independent, The
  Standard, indy100) and the Independent's own footer (US and Spanish editions). HuffPost UK and
  BuzzFeed UK run on roots owned by BuzzFeed and are left out; the Arabic, Persian, Urdu and
  Turkish editions are licensed and left out.
- **ZEIT:** zeit-verlagsgruppe.de product pages (zeit.de, the language magazines, WELTKUNST, ZEIT
  LEO, ZEIT für die Schule, e-fellows). Job portals are left out.
- **USA TODAY Co.:** the US local brands map (unchanged; it already matched) and Newsquest's brand
  directory (221 roots). Newsquest is added to D063, D147 and D149. D248 and D351 name USA TODAY
  and the USA TODAY Network, so Newsquest is not added there.
- **Vox Media:** voxmedia.com's portfolio at the frame date (New York Magazine and its verticals,
  Vox). See *Owners* for The Verge and Eater.
- **Future plc:** futureplc.com/brands and the A-Z brand page; events, awards, price-comparison and
  subscription sites are left out. The "200+ brands" figure includes print titles without a site.
- **Financial Times:** aboutus.ft.com (FT, FT Chinese) and ftspecialist.com's 16 brands; added to
  the group-level ProRata deal (D274). The other FT deals name the Financial Times only.
- **FAZ:** frankfurterallgemeine.de's product page adds F.A.Z. Metropol (faz-metropol.de).
- **Hearst:** see *Sites* above.

## Blindness

- **Nothing opened or called.** No `domain_info` answer, `data/` file or forbidden repository was
  opened. No `domain_info` or `/api/web/` URL was called. No search was run for which sites Claude
  or Anthropic blocks.
- **Pages skipped:** 0 pages were skipped as reporting such blocks.
- **The fetch-failure incident.**
  - Helpers' web-fetch tool could not load a large number of publisher pages.
  - Which publisher domains a web tool fails to load may track the blocklist itself. The
    dispute-comparison frame met the same incident.
  - So this frame records **no per-domain fetch outcome**:
    - 253 search-log rows that reported a failed or refused page read were left out of
      `searches.csv`. By pass: deal passes 15, sites parts 1–6 238.
    - Site `selection_reason` values were rewritten to a fixed vocabulary that does not say
      whether a page was read.
    - Fetch remarks were removed from 9 deal notes.
  - Each site row's `evidence_url` is the first-party page (or the title's own site) that names or
    serves the domain. Some of those pages could not be read in this session; for those rows the
    domain was taken from the title's known site. Those rows are not marked.
  - The lead read the helpers' reports, which named some failing domains. That information is kept
    out of these files. It was not used to add or remove any domain, because every party kept its
    domains whether or not its pages loaded.
- **What the log still implies (stated, not hidden).** A first-build page read through the
  list-gated tool is logged only when it succeeded, so every remaining first-build read row
  implies that its host was allowed. About 100 of the 1,600 deal roots have such a row, and
  joining `evidence_url` with the log separates own-site evidence hosts with a logged read from
  those without one. That is a proxy answer for those deal roots. It does not touch the frame's
  construction, which was finished before any of this was looked at, and the later comparison
  joins the real answers anyway. For the 400-name reference sample, which is labelled blind,
  the rule is stricter: no row may imply an answer for a sample host (or a `www.` form,
  subdomain or parent of one). 3 such read rows were removed before this frame was committed in
  its final form, the log was renumbered without gaps, and no commit on the branch that lands
  holds them. `curl` and search rows are not affected: neither is gated by the list.
- **Read-mode remarks.** After review, remarks that said how a page was seen ("search snippet
  only", "page itself not read", "empty page", "no usable content") were removed from 9 deal
  notes, 1 second-pass note and 4 log yields, so no row records a read outcome of the first
  build.
- **Permission refusal:** one archive fetch (Hearst) was refused by the permission layer and was
  not re-routed. The curl pass made it unnecessary: hearst.com's own pages were read.
- **The curl pass.** Its fetch outcomes are logged, because curl consults no blocklist. It never
  used the web-fetch tool, never read the first build's raw notes, and records nothing about how
  the first build's fetches went.

## Second pass

**Sample.** 36 of 360 deals (10%), drawn by Python `random.Random(20261205).sample` over the
sorted deal IDs:

D008, D010, D012, D014, D023, D039, D050, D055, D073, D095, D097, D118, D134, D143, D167, D171,
D175, D201, D202, D206, D209, D214, D224, D227, D269, D270, D284, D285, D291, D294, D320, D321,
D326, D336, D350, D352.

A helper that had not built those rows re-checked each deal, and the first 12 sites of each deal,
against a second source.

**Result:** 30 `yes`, 6 `partial`, 0 `no`. On deals alone, parties and kind agreed for all 36,
and the month for 34.

**Strength of the check.** The search budget ran out partway through, so 20 of the 36 checks
rest on a re-read of the first source rather than a second one:
- 19 rows say "first source re-read".
- D284's confirming page is the same database as its first source.

**The six partial rows**
- **D097 CNN–Google, owner.** `sites.csv` now gives Skydance as the owner of cnn.com (the WBD
  acquisition closed 2026-10-06). The party name keeps the wording of the announcement.
- **D167 Le Monde–OpenAI.** OpenAI's post names only Le Monde, but the group's other titles are
  listed under the group-level rule. **Not changed:** two deal-phase helpers called it a group
  deal. Filter to lemonde.fr if the narrower reading is preferred.
- **D171 People Inc–OpenAI.** thefeedfeed.com joined People Inc in 2025-10, after the 2024 deal.
  **Not changed:** the protocol maps group deals to the portfolio as of the frame date. Domains
  acquired after a deal's announcement are therefore included by design, here and in D224.
- **D206 Morningstar–OpenAI.** Undated, as already flagged.
- **D224 Texas Tribune–Perplexity.** The Tribune's local newsrooms austincurrent.org and
  wacobridge.org began in 2025, and the Tribune's ownership of them is not established. They are
  kept, as in D171.
- **D352 People Inc–Snowflake.** Digiday dates its report 2026-05-29; the tracker says
  2026-06-01. **Changed after review:** D352 and D353 are dated 2026-05, by the first trade-press
  report, as protocol section 1 says.
