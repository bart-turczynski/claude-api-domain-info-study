# News vs other refusal contrast, against the human labels

Written 2026-12-05, after both labelling passes and the adjudication were finished (`reference/README.md`). Script: `scripts/news_correction.py`; every number below is in the generated [tables](news-correction-tables.md) and [CSV](news-correction.csv).

## The question

The paper's headline contrast uses the probe's "news-like" signal (a Wikidata news or media P31 label, or a Curlie News path on a root listing): news-like names are refused at 17.6% against 0.66% of the rest, and hold 63.6% of refusals. (Rebuilt from the current columns, as the reference sample's draw does: 6,101 news-like names, 1,076 refused. The paper's 6,088 and 1,075 come from the probe's exact-URL run.) The signal misses publishers that Wikidata and Curlie do not list, and it takes in TV, radio, magazines and journals. This note replaces the signal by the human label and asks whether "refusals are mostly news" still holds, and whether "news" should read "news and media".

## Method

**No misclassification model is needed.** The refusal is known for every name, and the reference sample was drawn in strata of it (all refused names; allowed and news-like; allowed and not news-like in 8 rank and recognition cells) and labelled blind to it. Each population total of human-labelled publishers is estimated stratum by stratum (population x share labelled), and every quantity is a ratio of those totals. The refused stratum is split by the news-like signal, which is known for all 1,692 refused names (1,076 news-like, 616 not): the 150 drawn refused names are a simple random sample, so each part is one too. That gives 11 strata.

**Three definitions of "news"** (labels.md v1):

- *publisher*: `news_publisher = yes`, the label rule (recurring, edited coverage of current events). It includes trade, sport and entertainment news.
- *publisher or editorial*: also `site_type` editorial, that is lifestyle, hobby and review magazines and other staff-written sites (Q3 left them out of publisher, to be grouped at reporting time).
- *media, broad*: also `site_type` entertainment: TV networks' sites, streaming, games, sport clubs. Broader than "news and media" means, so it serves as an upper reading only.

**Intervals.** A first plan used a stratified bootstrap. A Codex review (2026-12-05) pointed out that a bootstrap, and a Taylor variance, collapse to zero in a cell where no publisher was sampled. Seven of the 8 allowed, not-news-like cells have none, so either method would hide how many publishers the metadata misses. Each stratum's total therefore gets an exact hypergeometric interval (sampling without replacement), at level 1 - 0.05/11 so that all 11 hold together at 95% or more (Bonferroni), and each quantity's interval is its range over that box. Quantities that read only the refused strata (the share of refusals that are publishers, and the signal's accuracy among refused names) take their bounds from those two strata alone, at 1 - 0.05/2 each. The rate ratio takes the bound of one rate over the bound of the other. Names labelled `unknown` count as not news in the estimate and at each lower limit, and as news at each upper limit. The intervals are conservative by design.

**Doc-leak flag.** Each figure is also given without the 44 names of `reference/answer-seen-in-docs.csv` (38 of them refused), whose answer the labeller may have read in the study notes. The rest of each stratum then stands for its population, which assumes the flagged names are not different from the others. Without them, no share or rate moves by more than 2.5 points, and the rate ratio by about 0.9 (the tables).

### Broadcaster tag

Written 2026-12-05 before the rule was run; the reporting groups that use it are in `labels.md`, "Reporting groups". The v1 labels give TV and radio no value of their own (`editorial` when the homepage is news, `entertainment` otherwise), so a fixed rule tags them. Script: `python3 -I scripts/news_correction.py broadcasters`, which writes `reference/broadcasters.csv`; `check` fails unless that file is what the rule gives now.

**Scope.** Every sample name in `reference/labels-final.csv` whose `site_type_final` is `editorial` or `entertainment`. Other names get no tag (0).

**Sources, in order.** The first source that speaks settles the name; a source that has nothing on the name is silent. A source speaks with a hit, or, for Curlie, with a programme-only listing (below), which settles the name as unresolved with tag 0, so the homepage is not read for it.

1. **Wikidata.** The P31 labels of the name's items (`data/derived/wikidata-facts.csv`, column `wd_p31_label`; items separated by `;`, labels within an item by `|`). Broadcaster when any label matches, case-insensitive, as a search:
   `\b(?:broadcaster|broadcast(?:ing)? (?:company|corporation|network|organi[sz]ation|station)|(?:television|tv|radio) (?:station|channel|network|company)|(?:specialty|cable|generalist|subscription|business|children's interest|general programming|national broadcast) channel|all-news radio|public broadcasting)\b`
   except the label `web broadcaster`. This takes in television station, television channel, television network, radio station, radio network, broadcaster, public broadcaster, regional and state broadcasters, specialty and cable channels. It leaves out programmes and genres (television program, television series, radio program, news broadcasting), streaming (Internet television, internet radio, video streaming service, streaming media, web broadcaster), podcast networks, social media, YouTube channels and production companies.
2. **Curlie.** The paths of the name's root listing (`data/derived/curlie-columns.csv`, rows with `cl_match_kind = root`, column `cl_cats`; paths separated by `;`, segments by `/`). Broadcaster when a path has a segment that is exactly one of: `Television`, `TV`, `Radio`, `Radios`, `Broadcasting`, `Broadcasters`, `International_Broadcasters`, `Broadcasters_and_Channels`, `Television_Stations`, `Broadcast_Television`, `Cable_Television`, `Public_Radio`, `National_Public_Radio`, `Talk_Radio`, `Radio_and_Television`, `Fernsehen`, `Rundfunk`, `Hörfunk`, `Fernsehen_und_Radio`, `Televisión`, `Televisione`, `Televisão`, `Rádio`, `Emissoras`, `Televisie`, `Televisieomroepen`, `Omroepen`, `Telewizja`, `Stacje_telewizyjne`, `Televizija`, `Radio_i_televizija`, `Televizyon`, `Televiziune`, `Televize`, `Televízia`, `Televízne_stanice`, `Televisi`, `TV_og_radio`, `TV_kanaler`, `Radios_et_télévisions`, `Телевидение`, `Телевизии`, `Радио`, `電視`, `電視台`, `电视`, `电视台`, `衛星放送`. The non-English segments are the counterparts found in the Curlie column's own vocabulary. Left out on purpose: telecommunications, internet TV and radio (`Internet-TV`, `Internet-Radio`, `网络电视`), cable and satellite operators (`Kabelfernsehnetz`, `Кабельное_телевидение`, `Спутниковое_телевидение`, `Pay-TV`), radio hobbies and equipment (`Ham_Radio`, `Two-Way_Radio`, `Packet_Radio`, `Radio_Controlled`) and genres (`Reality_TV`). A path whose matching segment is followed, anywhere later in the path, by a programme or person segment (`Programs`, `Programmes`, `Shows`, `Series`, `Personalities`, `Hosts`, `Sendungen`, `Fernsehsendungen`, `Programmi`, `Programas`, `Передачи`, `節目`) is about a programme or a presenter, not a station: it does not count. A name whose only matching paths are such paths is not tagged and goes on the unresolved list.
3. **Homepage**, only when Wikidata and Curlie are both silent. The stored title and description (`data/raw/reference-homepages-20261124/fetch.jsonl`; the latest record per name wins), joined by a space, matched case-insensitive:
   - *strong*, tag 1: `\b(?:tv|television|radio)[ -](?:channel|station|network)s?\b|\bcha[iî]nes?\b[^|.]{0,40}\b(?:t[ée]l[ée]vision|tv\b)|\bkana[łl]\w*\s+telewizyjn|\bfernsehsender\b|\bradiosender\b|\brundfunk|\bemisoras?\b|\bradiodifus|\b\d{2,3}[.,]\d\s?fm\b|\bbroadcaster\b|телеканал|радиостанц|\bтв[ -]канал|电视台|電視台|放送局`
   - *weak*, tag 0 and on the unresolved list: no strong hit but `\bbroadcast(?:ing|s)?\b|\btv\b|\btelevision\b|\bt[ée]l[ée]vision\b|\bradio\b|\bfernsehen\b|\btelewizj|\bтелевиден|\bрадио\b|电视|電視|放送`. A site about TV (listings, celebrity news, streaming) says "TV" as often as a station does, so a bare word does not settle the name.

**Record.** One row per name in scope, sorted by name: `name`, `broadcaster` (0 or 1), `source` (`wikidata`, `curlie`, `homepage` or `none`: the source that settled the name, or the one that left it unresolved) and `unresolved` (1 for a Curlie programme-only hit or a weak homepage hit, for the maintainer to look at; the tag stays 0 meanwhile). The file holds names but no answer, stratum or `can_fetch`. The tag is evidence-based, not a label: it is not checked against the homepage by hand, and the unresolved names are listed, not decided.

### Audience regions

Written 2026-12-05 before the code that applies it. Each sample name gets one audience region from three columns of `reference/labels-final.csv` (defined in `audience-rule.md`, "Human reference label"): `audience_class_final` (`narrow`, `regional`, `broad`, `unknown`), `audience_countries_final` (ISO 3166 alpha-2 codes separated by `;`) and `audience_region_final` (region names from `scripts/reference_sample.py` REGIONS, separated by `;`). The region is a reporting category, like the groups in `labels.md`; it is not a label and changes none.

**EU 27** (ISO codes): `at`, `be`, `bg`, `cy`, `cz`, `de`, `dk`, `ee`, `es`, `fi`, `fr`, `gr`, `hr`, `hu`, `ie`, `it`, `lt`, `lu`, `lv`, `mt`, `nl`, `pl`, `pt`, `ro`, `se`, `si`, `sk`. Greece is `gr` (ISO), not the EU's own `el`. The United Kingdom (`gb`), Switzerland (`ch`), Norway (`no`), Iceland and the candidate countries are not in it.

**Named regions that count as EU:** `eu`, `benelux` (be, nl, lu) and `baltic` (ee, lv, lt), whose members all lie in the EU 27. No other named region counts: `dach` takes in Switzerland, `nordic` Norway and Iceland, `cee` and `balkans` non-EU neighbours, `anglo` and `francophone` reach far outside Europe, and the rest lie outside the EU altogether.

**Rule**, first match wins:

1. **broad**: class `broad`. Focus countries do not change it, whatever they are.
2. **unknown**: class `unknown`, or a `narrow` name with no country, or a `regional` name with no region (the label rules allow neither of the last two; the rule places them anyway).
3. **US**: class `narrow` and the countries are exactly `us`. A narrow name aimed at the US and other countries (say `us` and `ca`) is not US.
4. **EU**: class `narrow` and every country is in the EU 27; or class `regional` and every named region counts as EU. For a regional name the named region decides, and focus countries do not change it (a regional `eu` name with a non-EU focus country is EU), as for broad.
5. **other national or regional** (`other`): every other `narrow` or `regional` name. That includes a narrow name whose countries mix EU and non-EU members, a narrow name with `us` and other countries, and a regional name with any region that does not count as EU (`francophone` with a French focus is other).

**What is present** (counted before the rule was coded; combinations only, no names). Of the 400 names:

| Class | Countries | Region | Names | Placement |
|---|---|---|---|---|
| broad | none | | 93 | broad |
| broad | one focus country (`us` 3, `in` 2, `be`, `cn`, `gb`) | | 8 | broad |
| unknown | none | | 12 | unknown |
| narrow | `us` | | 86 | US |
| narrow | one EU country (16 different) | | 86 | EU |
| narrow | one non-EU country (`gb`, `ch`, `no` among them) | | 104 | other |
| narrow | several, all non-EU, no `us` (2 sets) | | 2 | other |
| narrow | `us` with `ca`, or with `ca` and `gb` | | 2 | other |
| regional | none | `eu` | 1 | EU |
| regional | `gb` | `eu` | 1 | EU |
| regional | `be;nl` | `benelux` | 1 | EU |
| regional | none | `arab` | 2 | other |
| regional | `gb;us` | `anglo` | 1 | other |
| regional | `fr` | `francophone` | 1 | other |

That gives 101 broad, 12 unknown, 86 US, 89 EU and 112 other. No narrow name mixes EU and non-EU countries, no name has two regions, and none uses `dach`, `nordic`, `baltic`, `cee` or `balkans`: those placements are written for completeness.

## Results (publisher definition unless named)

| | News-like signal | Human label: publisher | Publisher or editorial | Media, broad |
|---|---|---|---|---|
| Share of refusals | 63.6% | **55.5%** (46.2 to 66.6) | **65.0%** (55.2 to 75.4) | 69.6% (60.2 to 79.1) |
| Refusal rate, news | 17.6% | 14.3% (1.75 to 29.8) | 14.1% (2.01 to 27.1) | 9.33% (1.94 to 23.7) |
| Refusal rate, other | 0.66% | 0.81% (0.54 to 1.65) | 0.64% (0.40 to 1.44) | 0.59% (0.34 to 1.44) |
| Rate ratio | 27 | 17.7 (1.1 to 55.0) | 22.0 (1.4 to 67.8) | 15.9 (1.3 to 69.9) |
| News names in the list | 6,101 | 6,588 (3,500 to 43,111) | 7,785 (4,428 to 44,989) | 12,622 (5,390 to 50,925) |

All names; intervals as above. Without the flagged names the publisher share is 57.4% (46.6 to 71.5) and the publisher-or-editorial share 65.7% (53.3 to 79.4).

**The share of refusals is well measured.** It rests on the 150 labelled refused names alone, and there the signal is accurate: 91.4% of refused publishers are news-like (80.2 to 97.1), and 79.8% of refused news-like names are publishers (70.1 to 87.5). The signal overstates the publisher share of refusals by about 8 points (63.6% against 55.5%), because about a fifth of the refused news-like names are not publishers: magazines and other editorial sites (9 of the 104 sampled), TV and entertainment sites (5) and corporate sites (5). The publisher share alone is a majority on the estimate but not at 95% confidence (lower bound 46%). Publishers together with magazines and other editorial sites are a majority at 95% confidence (lower bound 55%).

**The rates are not.** The publishers that the metadata misses sit almost all among allowed names, in cells of 249 to 39,265 names with 18 or 19 labelled each. One publisher turned up in those 150 names; on its weight it stands for about 2,200 publishers, a third of the estimated 6,600. The sample cannot rule out many more. At the conservative extreme, the allowed, not-news-like cells could hold up to about 38,000. So the publisher refusal rate is 14.3% on the estimate (against 17.6% for the signal) and the ratio to other names about 18 (against 27), but the simultaneous lower bounds (1.75% and 1.1) allow almost no contrast. They are worst cases, with every sparse cell at its extreme at once, not a likely value. The estimate itself says the contrast is large: about 14% against under 1%.

**What the non-publisher part of "news-like" is.** Among the sampled news-like names that are not publishers (21 refused of 104, 31 allowed of 100), most are editorial magazines (9 and 14) or TV and entertainment sites (5 and 10). The rest are corporate sites (5 and 1), associations (0 and 3) and a few others. Journals barely appear (1 and 1 `reference`). The site-type table is in the tables file.

## For the paper (W01)

> Against the human reference labels, news publishers make up an estimated 56% of refusals (95% interval 46% to 67%), and news publishers together with magazines and other editorial sites 65% (55% to 75%); the metadata signal's 64% counts some magazines and broadcasters as news. News publishers are refused at an estimated 14% against 0.8% of other names, but the sample measures that rate only loosely, since it cannot tell how many publishers the metadata misses among allowed names.

**Verdict.** "Refusals are mostly news" holds as an estimate, not as a bound: publishers are about 56% of refusals, and the interval reaches below half. "Refusals are mostly news and media" holds at 95% confidence: with magazines and other editorial sites the share is 65%, lower bound 55%. The paper should say "news and media", or "news publishers and magazines", and quote the publisher share beside it. The paper's 17.7% vs 0.66% rates (the probe's exact-URL run; 17.6% vs 0.66% on the rebuilt columns used here) should stay labelled as the news-like signal's, with the human-label estimate (14% vs 0.8%) beside them and the caveat that its interval is wide.

## Naming

The words the paper uses for "news" now follow one written rule (`labels.md`, "Reporting groups"), over the v1 labels and the broadcaster tag above. Four groups, first match wins:

- **news publishers**: `news_publisher = yes`, split by scope into general, local and specialist; sport and celebrity news with their own daily reporting are specialist publishers.
- **broadcasters**: TV and radio sites (the tag) that are not publishers, mostly TV channels' entertainment and replay sites.
- **magazines**: editorial sites that are not publishers (lifestyle, hobby, review).
- **other**: everything else, including the few names whose publisher answer is unknown.

**news and media** is the first three together.

**The tag.** Of the 207 sample names labelled editorial or entertainment, 29 are tagged broadcasters (24 by Wikidata, 3 by Curlie, 2 by the homepage). 19 of the 29 are publishers as well, so they count as news publishers; 10 form the broadcaster group. 7 names are unresolved and keep tag 0: one Curlie programme-only listing and six weak homepage hits. Four of the seven are publishers, whose group the tag does not change. One of the two homepage tags is a news agency whose description names the broadcasters it serves, so the publisher-broadcaster count is high by one. That does not move any group.

**Share of refusals by group** (all names; 95% bounds from the two refused strata, as for the other refused-only figures; the tables give the figures without the flagged names, which move no group by more than 2.5 points):

| Group | Share of refusals |
|---|---|
| news and media | **68.2%** (58.8 to 77.9) |
| news publishers | 55.5% (46.2 to 66.6) |
| of which general | 15.4% (8.3 to 27.4) |
| of which local | 26.3% (19.7 to 37.8) |
| of which specialist | 13.8% (7.6 to 25.4) |
| magazines | 9.5% (3.7 to 20.5) |
| broadcasters | 3.2% (0.7 to 12.3) |
| other | 31.8% (22.1 to 41.2) |

News publishers plus magazines give the 65.0% of the "publisher or editorial" definition, as they should. Broadcasters add about 3 points. They are a small group because a TV or radio site whose homepage is news is labelled a publisher. Local papers are the largest single part of refusals, about a quarter.

**What the news-like signal flags.** Of the 100 sampled allowed news-like names, 69 are news publishers (21 general, 20 local, 28 specialist), 14 magazines, 5 broadcasters and 12 other. 11 of the publishers are publisher-broadcasters. Among the 104 sampled refused news-like names, the counts are 83 publishers, 9 magazines, 4 broadcasters and 8 other. The signal's "news" is mostly publishers. The rest are magazines, broadcasters and other sites: about one name in five among refused names and three in ten among allowed ones.

**Wording for the paper.** Say "news and media" for the umbrella, and name its parts as "news publishers, magazines and broadcasters". Keep "news publishers" for `news_publisher = yes` only, with "local", "general" and "specialist" where the scope matters, and never let "news" alone stand for the umbrella. A sentence that fits:

> Against the human reference labels, news and media sites (news publishers, magazines and broadcasters) make up an estimated 68% of refusals (95% interval 59% to 78%). News publishers alone make up 56% (46% to 67%), and local papers are the largest part (26%). Magazines add 9% and TV and radio sites that are not news publishers 3%.

## Refusal make-up by audience region

A first, unweighted look at the 150 refused sample names suggested that refusals are made of different things by audience: US refusals mostly publishers, many of them local papers; EU refusals more magazines and broadcasters; broad international refusals almost never news. This section does that breakdown properly, by the region rule above and the reporting groups. It is the make-up of refusals, not a refusal rate per region; rates per region, per-country figures and the country models are out of scope.

**Method.** The refused names are post-stratified by the news-like signal into two strata, each a simple random sample of its part, as above. A region's share of refusals is the sum over the two strata of its estimated total, divided by the 1,692 refused names; its bounds are the sums of exact hypergeometric bounds at 1 - 0.05/2 per stratum, as for the group shares. A region's share for a group is A / (A + B), with A the refused names in region and group and B those in region but not in the group, each summed over the two strata. The four stratum totals (A and B in each stratum) get exact bounds at 1 - 0.05/4 each, so all four hold at once with 95% or more (Bonferroni over those four). A / (A + B) rises with each A and falls with each B, so its range over that box runs from A at its lower limits over A plus B at its upper, to the reverse. Each figure, taken on its own, holds at 95% or more; no family across rows or regions is claimed. Bounding A and B apart, though they come from the same draw, makes the intervals conservative. A name whose missing answers leave its group open (`possible_groups`) counts towards the group at the upper limit and away from it at the lower. The region has no such open end: `unknown` is a region of its own.

**Sampled refused names** (news-like / other stratum): US 30 / 7, EU 50 / 17, other 22 / 5, broad 2 / 17, unknown 0 / 0. Unweighted, US holds 37 refused names, 28 of them publishers (19 local); EU 67, 38 publishers, 10 magazines and 5 broadcasters; broad 19, 2 publishers. The first look's counts (38 US, 17 broad) differ, most likely because it set apart the two refused broad names with a focus country (one of them `us`), which the rule keeps broad.

**Make-up of each region's refusals** (all names; estimate and 95% interval for each figure on its own):

| | US | EU | Other national or regional | Broad |
|---|---|---|---|---|
| Share of all refusals | 23.9% (14.7 to 36.0) | 44.0% (31.9 to 57.0) | 17.4% (9.7 to 28.8) | 14.7% (8.3 to 24.2) |
| news and media | **81.6%** (45.3 to 97.5) | **76.5%** (51.5 to 92.3) | **79.3%** (36.3 to 98.2) | **8.3%** (0.5 to 59.7) |
| news publishers | 73.2% (37.9 to 94.9) | 53.6% (31.5 to 77.3) | 75.8% (33.1 to 97.4) | 8.3% (0.5 to 59.7) |
| of which local | 48.6% (21.3 to 81.8) | 25.0% (11.4 to 50.8) | 21.1% (4.2 to 66.5) | 0.0% (0.0 to 53.1) |
| magazines | 8.4% (0.5 to 45.1) | 15.5% (3.4 to 41.2) | 3.5% (0.2 to 47.3) | 0.0% (0.0 to 53.1) |
| broadcasters | 0.0% (0.0 to 31.6) | 7.4% (1.1 to 30.4) | 0.0% (0.0 to 41.6) | 0.0% (0.0 to 53.1) |
| other | 18.4% (2.5 to 54.7) | 23.5% (7.7 to 48.5) | 20.7% (1.8 to 63.7) | 91.7% (40.3 to 99.5) |

No refused name has an unknown audience (share 0.0%, 0.0 to 5.6). The tables give general and specialist publishers and the figures without the flagged names, which move no estimate by more than 8 points (the publisher share of other national or regional refusals, 75.8% to 83.4%); interval limits move by up to 17 points (the broad news-and-media upper limit, 59.7% to 76.9%).

**US against EU.** On the estimates, national refusals are news and media to about the same degree in both (82% and 76%), but of different kinds. US refusals are more often news publishers (73% against 54%), and local papers alone make up about half of them (49% against 25%). EU refusals hold more magazines and broadcasters (together 23% against 8%). The groups are small (37 and 67 sampled refused names), and every one of these intervals overlaps its counterpart. Overlap is no test of a difference, and none was made, so the pattern is indicative only. Broad international refusals stand apart on the estimates: about 92% of them are other sites and 8% news and media. Their interval (0.5% to 59.7%) still overlaps the national ones, though, and more so without the flagged names (upper limit 76.9%), and this contrast was not tested either; it is only far larger than the US against EU one.

**For the paper.** One sentence that fits:

> On the estimates, refusals of sites aimed at a US or an EU audience are mostly news and media alike (82% and 76%), with local newspapers about half of US refusals against a quarter of EU ones, and magazines and broadcasters 23% of EU refusals against 8% of US ones; refusals of sites aimed at a broad international audience are mostly other sites (an estimated 92%). These figures describe what refusals are made of, not how often each region is refused; they rest on 37 US, 67 EU and 19 broad refused names in the sample, and their intervals overlap, so the differences are indicative only.

## Limits

- The intervals are conservative (Bonferroni, worst case over all strata at once). A model that pooled the 8 allowed cells would narrow the rate intervals, but only by assuming that cells look alike.
- One labeller did both passes. Publisher agreement on the second look was 92% (κ 0.84) blind (`reference/README.md`).
- The country models are out of scope (maintainer, 2026-12-04), as are per-country error rates and relabelling the 100k.
