# Exposure frame notes

Built 2026-12-04, following the "Exposure frame" section of `plan.md`.

## Files

- `cases.csv` has 113 cases:
  - 23 A cases, taken from the lab's `disputes.csv`.
  - 87 V cases.
  - 2 V-reg cases.
  - 1 V-tm case.
  - 0 V-late cases.
- `parties.csv` has one row per named plaintiff. The owner cluster is recorded in `note` as `owner_cluster=…`.
  - Plaintiffs that are not used are kept on rows of their own, with `content_publisher=no`: individuals, represented classes, trade bodies, collecting societies, film, photo and video plaintiffs, and platforms.
- `sites.csv` has 1,417 hosts: 967 `named_party_site` and 450 `family_site`.
  - `registrable_root` is computed from the ICANN section of the PSL snapshot `psl-20261113`.
  - `in_tranco_100k` and `tranco_rank` come from `inputs/tranco/tranco_PY2NJ-top100k.csv` only.
- `searches.csv` has 59 entries, S001 to S059.
- `deals.csv` (in `study/country-explain/research/`) gained 200 `kind=lawsuit` rows, appended at the end. Existing rows are unchanged.
  - There is one row per publisher group, AI developer and case, for content-publisher clusters.
  - Non-AI co-defendants are dropped: Alphabet when Google is also named, Bright Data, SerpApi, Oxylabs, AWMProxy, Mark Zuckerberg and Stanford.
  - The Meta side of Carlson v. Anthropic and Meta (A-D18) is included.

## Sources covered

**Trackers and lists**
- ailawsuittracker.com
- The Chat GPT Is Eating the World tracker (its inline data, 210 rows)
- The Mishcon de Reya generative-AI tracker
- BakerHostetler-style and DMLA round-ups
- The Kluwer Copyright Blog and Wolters Kluwer legal blogs
- Press Gazette

**Pleadings read**
- Richner et al. v. Microsoft/OpenAI (V015)
- Times Publishing et al. (V019): the PDF was fetched but its text would not extract, so the helper read the plaintiffs and their outlets from the outlets' own pages.
- Elsevier et al. v. Meta (V048)
- Hachette et al. v. Google (V042)
- Advance Local et al. v. Cohere (V052)
- Toronto Star et al. v. OpenAI (V006): its Appendix A is the domain evidence for Torstar, Postmedia, The Globe and Mail, CP and CBC/Radio-Canada.

**Publisher pages:** first-party brand, portfolio and about pages and site footers, read by five helper passes. These are logged as S054 to S058, and each site row carries its own evidence URL.

## Sources that failed

- **Docket pages:** CourtListener docket pages returned HTTP 403, so complaint PDFs were taken from other hosts.
- **Case pages:** cms.law case pages returned 404, and the estudiovilaplana.com.ar page returned HTTP 403.
- **Clusters with no first-party page and no usable pleading list,** so they have no sites:
  - Yomiuri, Asahi, KBS
  - Folha
  - DPG Media, Mediahuis
  - ANI, Mobilguru
  - U.S. News, wikiHow
  - Emmerich (the papers of party `emmerich`)
  - AIM Media (all three parties), Casa Grande, D-R Media, Eagle Urban Media, Iowa Information, Sentinel Media, White Mountain
  - This Is Reno, East Greenwich News, SwimSwam, TAPinto
  - Gerencia 360 (no site found)
- **Tribune Publishing papers:** no first-party page was found for the Tribune papers named in the Alden suits (Chicago Tribune, NY Daily News, Orlando Sentinel, Sun Sentinel, Hartford Courant, Morning Call, Daily Press, Virginian-Pilot) or for the Daily Camera. The Alden cluster is covered only by the 8 MediaNews Group papers' own sites.

## Judgment calls

**Scope**

- **Counted as AI developers:**
  - Brave (search and AI answers).
  - HowardsHome (Knowledge Exchange B.V.), whose case was decided 2024-10-30.
  - Google in the antitrust or unfair-competition suits over AI Overviews: Penske, Chegg, and Helena World Chronicle with Emmerich.
- **Excluded as not suits against an AI developer:**
  - DJV v. Süddeutsche Zeitung.
  - Apress v. Anna's Archive and v. WeLib; Atlantic Recording v. Anna's Archive (shadow libraries).
  - Alcon v. Tesla.
  - UMG v. DistroKid.
  - AFM v. WMG.
  - Google v. SerpApi.
  - BoligPortal v. ReData.
- **Not an exposure:** Mumsnet sent a letter only.
- **Grouped rows:**
  - V078 (EVOX), V079 (Ted Entertainment) and V086 (individual plaintiffs) are grouped, aggregate rows.
  - V086 carries no publisher.

**Content-publisher classification**

- **Coded `no`:**
  - Collecting societies and trade bodies: GEMA, KODA, SOCAN, DPCMO, SNE/SGDL/SNAC, FIP, Authors Guild, Pictoright, IPA, EPC.
  - Film, TV, photo and video plaintiffs.
  - Gracenote, Reddit and EPE.
  - Artist- or author-owned companies, as in the lab's A frame: Poseidon Wave Media, Attack the Sound, Cambronne.
- **Coded `yes` as reference:** Chegg and wikiHow.
- **Coded `yes` as news:**
  - The Korean broadcasters, because they sued over news content.
  - The MU Fanatics supporters' club, because it runs a fan news portal.

**Ownership as of 2026-11-11 (owner cluster = ultimate parent)**

- **Bertelsmann:** Concord and BMG are clustered under Bertelsmann, whose BMG page describes the 2026 combination with Concord. As a result Bertelsmann is in both A and V, through BMG/Concord and Penguin Random House.
- **Woodbridge:**
  - The Globe and Mail and Thomson Reuters share the Woodbridge cluster (Thomson family).
  - So Woodbridge is in both A and V.
  - The lab treated the Globe as its own cluster.
- **CNN:** parent is Skydance, after the WBD acquisition closed 2026-10-06.
- **Vox Media:** Vox Media (New York Magazine, Vox) is now owned by Lupa Systems. The Verge, Eater, SB Nation, Popsugar, The Dodo, Punch and Thrillist went to Penske's PMX and are listed as Penske `family_site`.
- **AIM:** the AIM Indiana and Midwest titles moved to HD Media on 2026-09-01. AIM Texas's parent is not confirmed.
- **Merged clusters:**
  - Florida Trend into Times Publishing (Tampa Bay).
  - Contemporary Media (Memphis Flyer) into Noisy Creek, after joining it in Aug 2026.
  - Machias Valley News into The Calais Advertiser (same publisher).
- **Kept as separate clusters:**
  - Ojai Media, with its own cluster, because no Emmerich ownership link was found.
  - El Crepusculo, kept apart from The New Mexican even though the Taos News calls the New Mexican a sister paper.
  - Round Hill, kept apart from Concord.
- **Dropped site:** Chattanooga Times Free Press, because its footer reads "A Firecrown company".
- **Kept sites in joint operating agreements:** fortwayne.com (Ogden), detroitnews.com and tucson.com (USA TODAY Co.). They are flagged in `selection_reason`.

**Sites**

- **Site kind:**
  - Sites the complaint claims as a portfolio are `named_party_site`, for example CherryRoad's ~102 outlets, Ogden "and affiliates", and Appendix A of V006.
  - Group sites of a non-plaintiff owner are `family_site`.
- **Not listed:**
  - Licensee-run international editions (Forbes regional, most Condé Nast international).
  - Non-content brands of Ziff Davis and Penske.
- **Pleading typos:** the typos in V006 Appendix A (`anadianfamilyoffices.com`, `ancouverprovince.com`) are kept as pleaded, not corrected.
- **Lab A-frame sites:** these are carried over for the A clusters. The lab's carry-over and legacy hosts are left out.

**Classes**

- **No V-late cases:** no suit filed after 2026-11-11 was found by 2026-12-04.
- **Carlson v. Anthropic and Meta** (2026-11-19) is an A case. Its Meta side would be V-late; it is recorded in `deals.csv`.
- **V-reg and V-tm hold no content-publisher party:** the IPA and EPC are trade bodies, and TradeSun is not a content party.

## Exposure summary (content-publisher owner clusters)

| Class | Owner clusters | With ≥1 root in Tranco 100k | Distinct roots in 100k |
|---|---|---|---|
| V, primary (not in A) | 100 | 45 | 344 (160 from `named_party_site`) |
| V and A (shown apart) | 14 | 8 | 34 |
| V-late | 0 | 0 | 0 |
| V-tm | 0 | 0 | 0 |
| V-reg | 0 | 0 | 0 |

The 14 A∩V clusters are:
- abilene, bertelsmann, chickensoup, cognella
- cp, elvis-group, postmedia, reservoir
- round, sony, torstar, umg
- wmg, woodbridge

## Known gaps

**Missing domains**

- **Clusters with no sites** (listed above) count as clusters with 0 roots, which lowers the share with a 100k root.
- **Alden** coverage is partial. The 7 dailies added to Chicago Tribune v. Perplexity are not named individually.
- **USA TODAY Co.** is listed from its local-brands map rather than from the plaintiff list.
- **Newsquest's** UK brands are not listed.
- **UMG, Sony and WMG** are covered only by their label sites, because no group portfolio page was fetched. Warner Records is missing.

**Unverified parents** (from secondary sources only)

- McGraw Hill under Platinum Equity.
- WMG under Access Industries.
- SBS and MBC.
- Hachette, which goes through Louis Hachette Group to Lagardère, with Bolloré unverified.
- The family owners of The Atlantic, Forbes, the LA Times, Newsday, The Seattle Times and the NYT are noted but not first-party verified.

**Cases**

- Chinese cases are not covered.
- National filing dates for the Hungarian references (V040, V043, V044) are given as "before" the CJEU lodging date.
- FIP v. OpenAI (V008) rests on conflicting reports.

**Blindness**

- One incident: while mapping international sites, a helper reported which publisher domains its web-fetch tool would not retrieve.
- That information is kept out of these files.
- Clusters affected by it were not re-fetched, so their sites rest on pleadings or are missing.
