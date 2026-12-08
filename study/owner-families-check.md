# Owner families: runs and hand looks

## Revised Wikidata rule: run of 2026-11-14

Rule: the revised "Wikidata families" section of `owner-families.md`, committed before this code and run. Label families are unchanged. Inputs: the same PSL copy and owners run as below (`data/raw/psl-20261113`, `data/raw/wikidata-owners-20261113`), plus the parent-classes run `data/raw/wikidata-owner-classes-20261114`: 3,173 P749 parents in 16 batches, with no failed request. Git keeps its `.sha256`. The columns file is the one the owners run asked about (sha256 `9553aa1f…`), the exact-URL copy of the `root`-only P856 run of 2026-11-13. `columns` and `summary` were each run twice from the stored runs, and both outputs came out byte-identical.

### Run counts

- Items 37,470. 5,110 have a truthy P749 parent (3,173 distinct parents); 1 redirected; 174 values hidden by a preferred value, 96 deprecated dropped, 14 somevalue/novalue.
- 349 parents are in the four state classes and are dropped; 4,290 items keep a parent.
- Names by key basis: 3,639 `parent`, 564 `anchor`, 24,827 `item`, 373 `several-parents` (in no family), 2 `several-anchors` (in no family; `samsung.com` and `newscorp.com`).
- Names in a Wikidata family: 3,255 in 1,115 families (first rule: 7,782 in 1,460). The largest has 22 names; no family is large, so the "kept" and "dissolved" rows are equal.

### Block share, per name and per family

Per name, 1,692 of 100,000 names are refused (1.69%). Per unit (`owner-families.csv`):

| view | large families | units | refused if any | refused if all | mean |
|---|---|---|---|---|---|
| wikidata | kept or dissolved | 97,860 | 1.65% | 1.61% | 1.63% |
| combined | kept | 86,419 | 1.72% | 1.41% | 1.54% |
| combined | dissolved | 86,765 | 1.72% | 1.40% | 1.53% |

The label rows are unchanged (below). 156 refused names are in Wikidata families. 44 families have every name refused, and 32 are split, led by Prensa Ibérica (4 of 5 refused), Vend Marketplaces (`aftonbladet.se`, `blocket.se`, `schibsted.com` refused, `avito.ma` not) and Business Insider (3 of 4).

### The 50 largest Wikidata families, read by hand

The 50 largest are 22 to 7 names. Every name was read, including those the listing cuts off. False merges are recorded here, not patched.

- **Partly false (2).**
  - `W:Q83389` Turkish Radio and Television (8): `eba.gov.tr`, the education ministry's platform, joins the TRT channels.
  - `W:Q7414` Disney (8): `infoseek.co.jp` and `infoseek.com` join through a stale parent statement.
- **State bodies outside the four classes (2).** These are correct as Wikidata states them, but the parent is a state body the classes miss: `W:Q1629075` SASAC (9: China Mobile, China Telecom, China Unicom, State Grid and others) and `W:Q6005` Cabinet Office of Japan (8). The rule keeps them; changing the classes now would tune the rule on its outcome.
- **Membership more than ownership (1).** `W:Q35572` UEFA (21): the European national football associations only. `fifa.com`, `ussoccer.com` and `cbf.com.br` are gone.
- **Correct, or plausible as stated (45).** The University of California, CSU, Texas, SUNY, Ohio, Wisconsin, North Carolina, Georgia, Florida and Maryland systems; the University of London; Leibniz and Helmholtz; the Federal Reserve (12); the United Nations (8) and its Economic and Social Council (8); and companies under their parent: Google LLC (16), Google Search (12), Alphabet (8), Skyscanner, Amazon, LVMH, Alibaba, Orange, Vodafone, Zalando with About You, Adeo, Ahold Delhaize, Pepkor, Deutsche Telekom, Cisco, Booking Holdings, Microsoft (with GitHub and Skype), Delivery Hero, Sony, Inditex, VF, Toyota, Richemont, BBVA, Stellantis, Cencosud, Lidl, Kroger and Telefónica.

The rule splits genuine multi-level organizations, as written: Google appears as three families (Google LLC, Google Search, Alphabet) and the UN as two.

**The 14 false merges of the first rule.** The 11 Wikidata ones are gone. BlackRock (2: `blackrock.com`, `ishares.com`) and the Swiss Broadcasting Corporation (5: `srf.ch`, `rts.ch`, `rsi.ch`, `swissinfo.ch`, `srgssr.ch`) are now correct small families. Amedia and CVC are no families: `sky.com` sits under its own parent, and `aftonbladet.se` under Vend Marketplaces. CSU (22) no longer holds `ca.gov`, the UC campuses or `crossref.org`. Condé Nast (2) no longer holds `reddit.com`. The United States federal government and the Norwegian education ministry are dropped as states, CNRS is no family, UEFA has lost its non-European members, and Holtzbrinck (3) no longer holds `radiotimes.com`. The six state-owner families are gone too. The 3 label ones (`L:nic`, `L:dns`, `L:gov`) remain, since the label rule is unchanged. So 3 of the 14 remain, and the new top 50 adds 2 partly false Wikidata families and 2 state bodies outside the classes.

### Listing (generated)

Made by `python3 -I scripts/owner_families.py families --facts data/derived/wikidata-facts.csv --out <file>`, with the default runs (`wikidata-owners-20261113`, `wikidata-owner-classes-20261114`, `psl-20261113`). Its largest 50 cover both columns, so it shows only the Wikidata families from 22 names down; the 50 read above run down to 7 names.

Largest 50 families (both columns; `*` marks a refused name, first 12 names by rank)

| # | column | family | names | refused | names (by rank) |
|---|---|---|---|---|---|
| 1 | label | L:google | 206 | 0 | google.com, googleapis.com, googleusercontent.com, google.cn, google.de, google.com.hk, google.co.uk, google.com.br, google.fr, google.ca, google.co.jp, google.co.in, ... (+194) |
| 2 | label | L:nic | 102 | 0 | nic.ru, nic.uk, nic.do, nic.io, nic.de, nic.fr, nic.microsoft, nic.cz, nic.ai, nic.ch, nic.ir, nic.es, ... (+90) |
| 3 | label | L:flashscore | 42 | 0 | flashscore.com, flashscore.com.ng, flashscore.fr, flashscore.mobi, flashscore.ninja, flashscore.co.uk, flashscore.co.za, flashscore.com.br, flashscore.pl, flashscore.es, flashscore.com.tr, flashscore.co.id, ... (+30) |
| 4 | label | L:dns | 36 | 0 | dns.google, dns.cn, dns.br, dns.ne.jp, dns.com, dns.jp, dns.pt, dns.it, dns.eu, dns.nl, dns.kr, dns.id, ... (+24) |
| 5 | label | L:blogspot | 35 | 0 | blogspot.com, blogspot.co.uk, blogspot.de, blogspot.ca, blogspot.com.es, blogspot.fr, blogspot.it, blogspot.in, blogspot.com.au, blogspot.jp, blogspot.com.br, blogspot.nl, ... (+23) |
| 6 | label | L:decathlon | 32 | 0 | decathlon.fr, decathlon.es, decathlon.it, decathlon.in, decathlon.pl, decathlon.de, decathlon.be, decathlon.com.tr, decathlon.pt, decathlon.net, decathlon.com, decathlon.co.uk, ... (+20) |
| 7 | label | L:tripadvisor | 32 | 0 | tripadvisor.com, tripadvisor.co.uk, tripadvisor.fr, tripadvisor.es, tripadvisor.it, tripadvisor.in, tripadvisor.de, tripadvisor.com.br, tripadvisor.ca, tripadvisor.com.au, tripadvisor.ru, tripadvisor.com.hk, ... (+20) |
| 8 | label | L:skyscanner | 30 | 0 | skyscanner.net, skyscanner.co.in, skyscanner.es, skyscanner.it, skyscanner.com, skyscanner.de, skyscanner.fr, skyscanner.com.br, skyscanner.com.sg, skyscanner.ca, skyscanner.jp, skyscanner.ch, ... (+18) |
| 9 | label | L:amazon | 29 | 0 | amazon.com, amazon.dev, amazon.co.uk, amazon.de, amazon.co.jp, amazon.fr, amazon.ca, amazon.in, amazon.es, amazon.it, amazon.com.br, amazon.com.au, ... (+17) |
| 10 | label | L:vinted | 29 | 0 | vinted.fr, vinted.com, vinted.de, vinted.co.uk, vinted.es, vinted.it, vinted.pl, vinted.lt, vinted.net, vinted.be, vinted.pt, vinted.hu, ... (+17) |
| 11 | label | L:zalando | 27 | 0 | zalando.de, zalando.fr, zalando.nl, zalando.es, zalando.pl, zalando.it, zalando.ch, zalando.com, zalando.be, zalando.at, zalando.se, zalando.dk, ... (+15) |
| 12 | label | L:jysk | 25 | 0 | jysk.de, jysk.pl, jysk.ro, jysk.gr, jysk.com, jysk.ca, jysk.dk, jysk.nl, jysk.es, jysk.se, jysk.ua, jysk.ch, ... (+13) |
| 13 | label | L:ticketmaster | 25 | 0 | ticketmaster.com, ticketmaster.co.uk, ticketmaster.ca, ticketmaster.de, ticketmaster.com.mx, ticketmaster.com.br, ticketmaster.nl, ticketmaster.ph, ticketmaster.es, ticketmaster.ie, ticketmaster.com.au, ticketmaster.fr, ... (+13) |
| 14 | label | L:airbnb | 24 | 0 | airbnb.com, airbnb.net, airbnb.fr, airbnb.co.uk, airbnb.com.br, airbnb.co.in, airbnb.ca, airbnb.de, airbnb.it, airbnb.com.au, airbnb.es, airbnb.co.kr, ... (+12) |
| 15 | label | L:transfermarkt | 24 | 23 | transfermarkt.es*, transfermarkt.com.tr*, transfermarkt.co.id*, transfermarkt.com*, transfermarkt.it*, transfermarkt.fr*, transfermarkt.com.br*, transfermarkt.us*, transfermarkt.co.uk*, transfermarkt.technology, transfermarkt.de*, transfermarkt.jp*, ... (+12) |
| 16 | label | L:ebay | 22 | 0 | ebay.com, ebay.de, ebay.co.uk, ebay.it, ebayimg.com, ebaystatic.com, ebaycdn.net, ebay.ca, ebay.com.au, ebay.fr, ebay.es, ebay.be, ... (+10) |
| 17 | label | L:locanto | 22 | 0 | locanto.com.mx, locanto.org, locanto.com.au, locanto.com.ar, locanto.cl, locanto.com.co, locanto.com, locanto.ca, locanto.co.uk, locanto.co.za, locanto.es, locanto.sg, ... (+10) |
| 18 | wikidata | W:Q815352 (California State University) | 22 | 0 | sdsu.edu, sjsu.edu, csun.edu, calpoly.edu, sfsu.edu, fullerton.edu, csusm.edu, csulb.edu, csuchico.edu, calstate.edu, csus.edu, humboldt.edu, ... (+10) |
| 19 | wikidata | W:Q35572 (Union of European Football Associations) | 21 | 0 | tff.org, thefa.com, mlsz.hu, dfb.de, fff.fr, rfef.es, fpf.pt, rfs.ru, oefb.at, fotball.no, dbu.dk, figc.it, ... (+9) |
| 20 | label | L:adidas | 20 | 0 | adidas.com, adidas.co.uk, adidas.de, adidas.com.br, adidas.fr, adidas.es, adidas.jp, adidas.pl, adidas.it, adidas.co, adidas.ca, adidas.com.ar, ... (+8) |
| 21 | label | L:pinterest | 20 | 0 | pinterest.com, pinterest.net, pinterest.co.uk, pinterest.de, pinterest.fr, pinterest.ca, pinterest.es, pinterest.com.au, pinterest.it, pinterest.jp, pinterest.ru, pinterest.com.mx, ... (+8) |
| 22 | label | L:lidl | 19 | 0 | lidl.com, lidl.de, lidl.es, lidl.fr, lidl.pl, lidl.it, lidl.cz, lidl.co.uk, lidl.nl, lidl.be, lidl.ro, lidl.sk, ... (+7) |
| 23 | label | L:stripchat | 19 | 1 | stripchat.com*, stripchat.mov, stripchat.webcam, stripchat.run, stripchat.porn, stripchat.io, stripchat.cam, stripchat.org, stripchat.global, stripchat.be, stripchat.vision, stripchat.dad, ... (+7) |
| 24 | label | L:yandex | 19 | 0 | yandex.net, yandex.ru, yandex.com, yandex.com.tr, yandex.kz, yandex.by, yandex.uz, yandex.md, yandex.tm, yandex.cloud, yandex.fi, yandex.co.il, ... (+7) |
| 25 | label | L:espn | 18 | 0 | espn.com, espn.com.ve, espncdn.com, espn.com.br, espn.com.ar, espn.com.mx, espn.net, espn.in, espn.co.uk, espn.com.co, espn.com.do, espn.com.au, ... (+6) |
| 26 | label | L:gettyimages | 18 | 0 | gettyimages.com, gettyimages.in, gettyimages.co.uk, gettyimages.ca, gettyimages.de, gettyimages.fr, gettyimages.it, gettyimages.com.au, gettyimages.es, gettyimages.com.mx, gettyimages.ae, gettyimages.com.br, ... (+6) |
| 27 | label | L:vodafone | 18 | 0 | vodafone.de, vodafone.pt, vodafone.com, vodafone.it, vodafone.com.tr, vodafone.co.uk, vodafone.cz, vodafone.com.au, vodafone.es, vodafone.ind.in, vodafone.nl, vodafone.net.tr, ... (+6) |
| 28 | label | L:gov | 17 | 0 | gov.uz, gov.ru, gov.hu, gov.on.ca, gov.wales, gov.hr, gov.ro, gov.md, gov.bc.ca, gov.si, gov.sk, gov.ab.ca, ... (+5) |
| 29 | label | L:notino | 17 | 0 | notino.co.uk, notino.com, notinoimg.com, notino.ie, notino.cz, notino.pl, notino.de, notino.fr, notino.it, notino.ro, notino.hu, notino.ua, ... (+5) |
| 30 | label | L:zomato | 17 | 0 | zomato.com, zomato.restaurant, zomato.tw, zomato.pizza, zomato.ventures, zomato.today, zomato.durban, zomato.vodka, zomato.technology, zomato.joburg, zomato.com.pr, zomato.moscow, ... (+5) |
| 31 | label | L:freelancer | 16 | 0 | freelancer.com, freelancer.com.bd, freelancer.in, freelancer.no, freelancer.si, freelancer.co.uk, freelancer.ie, freelancer.sg, freelancer.com.au, freelancer.pk, freelancer.hk, freelancer.com.co, ... (+4) |
| 32 | label | L:news | 16 | 2 | news.com.au*, news.cn, news.ru, news.bg, news.am, news.com, news.co.uk*, news.ro, news.blog, news.jp, newscdn.vn, news.de, ... (+4) |
| 33 | label | L:olx | 16 | 0 | olx.pl, olx.com.br, olx.ua, olx.ro, olx.in, olx.com.pk, olxcdn.com, olx.pt, olx.org, olx.co.id, olx.kz, olx.uz, ... (+4) |
| 34 | label | L:toyota | 16 | 0 | toyota.com, toyota.jp, toyota.co.jp, toyota.de, toyota.com.br, toyota.ca, toyota.co.uk, toyota.es, toyota.fr, toyota.co.th, toyota.com.au, toyota.pl, ... (+4) |
| 35 | wikidata | W:Q95 (Google) | 16 | 0 | youtube.com, pki.goog, blogger.com, google.ca, waze.com, feedburner.com, google.pl, google.ch, google.ie, fitbit.com, kaggle.com, google.org, ... (+4) |
| 36 | label | L:5movierulz | 15 | 0 | 5movierulz.forex, 5movierulz.solutions, 5movierulz.fitness, 5movierulz.university, 5movierulz.ventures, 5movierulz.services, 5movierulz.institute, 5movierulz.recipes, 5movierulz.green, 5movierulz.academy, 5movierulz.delivery, 5movierulz.directory, ... (+3) |
| 37 | label | L:expedia | 15 | 0 | expedia.com, expedia.biz, expedia.ca, expedia.co.uk, expedia.co.jp, expedia.de, expedia.mx, expedia.com.au, expedia.fr, expedia.co.in, expedia.it, expedia.com.sg, ... (+3) |
| 38 | label | L:moe | 15 | 0 | moe.video, moe.gov.cn, moe.gov.om, moe.gov.sa, moe.gov.my, moe.gov.jo, moe.gov.eg, moe.edu.tw, moe.edu.cn, moe.edu.sg, moe.gov.ae, moeimg.net, ... (+3) |
| 39 | label | L:ns | 15 | 0 | ns.ph, ns.tr, ns.se, ns.ua, ns.gov, ns.nl, ns.at, ns.il, ns.ie, ns.nu, nsimg.net, ns.dp.ua, ... (+3) |
| 40 | label | L:thomann | 15 | 0 | thomann.de, thomann.fr, thomann.it, thomann.co.uk, thomann.nl, thomann.es, thomann.ro, thomann.pl, thomann.gr, thomann.at, thomann.pt, thomann.cz, ... (+3) |
| 41 | label | L:vogue | 15 | 12 | vogue.com*, vogue.co.uk*, vogue.it*, vogue.de*, vogue.fr*, vogue.in*, vogue.es*, vogue.co.jp*, vogue.mx*, vogue.com.au*, vogue.ua, vogue.co.kr, ... (+3) |
| 42 | wikidata | W:Q1319169 (Skyscanner) | 15 | 0 | skyscanner.net, skyscanner.co.in, skyscanner.es, skyscanner.it, skyscanner.com, skyscanner.de, skyscanner.fr, skyscanner.jp, skyscanner.ch, skyscanner.nl, skyscanner.com.au, skyscanner.pl, ... (+3) |
| 43 | wikidata | W:Q3884 (Amazon) | 15 | 0 | amazon.com, amazontrust.com, ring.com, amazon.in, primevideo.com, audible.com, abebooks.com, zappos.com, alexa.com, wholefoodsmarket.com, woot.com, camelcamelcamel.com, ... (+3) |
| 44 | wikidata | W:Q504998 (LVMH) | 15 | 0 | sephora.com, louisvuitton.com, tiffany.com, belmond.com, bulgari.com, fendi.com, tagheuer.com, lvmh.com, celine.com, guerlain.com, marcjacobs.com, hublot.com, ... (+3) |
| 45 | label | L:detran | 14 | 0 | detran.sp.gov.br, detran.rj.gov.br, detran.ba.gov.br, detran.mg.gov.br, detran.sc.gov.br, detran.pa.gov.br, detran.pr.gov.br, detran.pe.gov.br, detran.ro.gov.br, detran.ce.gov.br, detran.al.gov.br, detran.pb.gov.br, ... (+2) |
| 46 | label | L:orange | 14 | 0 | orange.fr, orange.com, orange.es, orange.mg, orange.pl, orange.be, orange.ro, orange.sk, orange.ma, orange.co.il, orange.eg, orange.jo, ... (+2) |
| 47 | label | L:sei | 14 | 0 | sei.sp.gov.br, sei.df.gov.br, sei.mg.gov.br, sei.rj.gov.br, sei.org, sei.gov.br, sei.al.gov.br, sei.ac.gov.br, sei.go.gov.br, sei.ma.gov.br, sei.pi.gov.br, sei.rio, ... (+2) |
| 48 | label | L:state | 14 | 0 | state.gov, state.co.us, state.ny.us, state.or.us, state.mn.us, state.tx.us, state.mi.us, state.ma.us, state.ar.us, state.ga.us, state.va.us, state.ct.us, ... (+2) |
| 49 | wikidata | W:Q170027 (University of London) | 14 | 0 | ucl.ac.uk, lse.ac.uk, kcl.ac.uk, qmul.ac.uk, city.ac.uk, gold.ac.uk, bbk.ac.uk, soas.ac.uk, lshtm.ac.uk, london.edu, royalholloway.ac.uk, sas.ac.uk, ... (+2) |
| 50 | wikidata | W:Q184478 (University of California) | 14 | 0 | berkeley.edu, uci.edu, ucla.edu, ucsd.edu, ucdavis.edu, ucsb.edu, ucsf.edu, ucsc.edu, ucr.edu, universityofcalifornia.edu, ucanr.edu, cdlib.org, ... (+2) |

Split families (some names refused, some not)

| column | family | names | refused | names (by rank) |
|---|---|---|---|---|
| label | L:transfermarkt | 24 | 23 | transfermarkt.es*, transfermarkt.com.tr*, transfermarkt.co.id*, transfermarkt.com*, transfermarkt.it*, transfermarkt.fr*, transfermarkt.com.br*, transfermarkt.us*, transfermarkt.co.uk*, transfermarkt.technology, transfermarkt.de*, transfermarkt.jp*, transfermarkt.co.za*, transfermarkt.pl*, transfermarkt.nl*, transfermarkt.co.in*, transfermarkt.com.ar*, transfermarkt.mx*, transfermarkt.gr*, transfermarkt.co.kr*, transfermarkt.be*, transfermarkt.world*, transfermarkt.ro*, transfermarkt.pe* |
| label | L:vogue | 15 | 12 | vogue.com*, vogue.co.uk*, vogue.it*, vogue.de*, vogue.fr*, vogue.in*, vogue.es*, vogue.co.jp*, vogue.mx*, vogue.com.au*, vogue.ua, vogue.co.kr, vogue.pl, vogue.gr*, vogue.com.tw* |
| label | L:archive | 9 | 7 | archive.org, archive.ph*, archive.is*, archive.md*, archive.li*, archive.vn*, archive.fo*, archive.today*, archive.org.au |
| label | L:idealo | 7 | 6 | idealo.de*, idealo.com, idealo.fr*, idealo.es*, idealo.it*, idealo.at*, idealo.co.uk* |
| label | L:rtl | 7 | 6 | rtl.fr*, rtl.nl*, rtl.de*, rtl.be*, rtl.lu*, rtl.hu*, rtl.hr |
| label | L:sci-hub | 6 | 5 | sci-hub.su, sci-hub.ru*, sci-hub.st*, sci-hub.box*, sci-hub.se*, sci-hub.in* |
| label | L:elle | 9 | 4 | elle.com*, elle.de*, elle.fr*, elle.in, elle.pl, elle.co.kr, elle.se, elle.hu, elle.com.au* |
| label | L:huffingtonpost | 9 | 4 | huffingtonpost.com, huffingtonpost.co.uk, huffingtonpost.jp*, huffingtonpost.fr*, huffingtonpost.ca, huffingtonpost.it*, huffingtonpost.es*, huffingtonpost.gr, huffingtonpost.com.au |
| label | L:businessinsider | 8 | 4 | businessinsider.com*, businessinsider.com.pl*, businessinsider.de*, businessinsider.in, businessinsider.com.au, businessinsider.es*, businessinsider.jp, businessinsider.nl |
| label | L:sport | 11 | 3 | sport.es*, sport.de, sport.ua, sport.cz, sport.pl*, sport.ro, sport.gov.cn, sport.ru, sport.ch, sport.blog, sport.fr* |
| label | L:marieclaire | 8 | 3 | marieclaire.com, marieclaire.fr*, marieclaire.co.uk, marieclaire.it*, marieclaire.ru, marieclaire.hu*, marieclaire.gr, marieclaire.com.au |
| label | L:dpgmedia | 4 | 3 | dpgmedia.cloud*, dpgmedia.net, dpgmedia.nl*, dpgmedia.be* |
| label | L:vox | 4 | 3 | vox.com*, voxmedia.com*, vox.rocks, vox.de* |
| label | L:news | 16 | 2 | news.com.au*, news.cn, news.ru, news.bg, news.am, news.com, news.co.uk*, news.ro, news.blog, news.jp, newscdn.vn, news.de, news.pn, news.at, newscdn.com.au, news.gov.hk |
| label | L:ok | 8 | 2 | okcdn.ru*, ok.ru, ok.xxx, ok.porn, ok.gov, ok.com, ok.de, ok.co.uk* |
| label | L:express | 7 | 2 | express.co.uk*, express.dhl, express.com, express.de*, express.ms, express.pk, express.com.pk |
| label | L:independent | 6 | 2 | independent.co.uk*, independent.ie*, independent.com, independent.com.mt, independent.org, independent.gov.uk |
| label | L:capital | 5 | 2 | capital.gr, capital.fr*, capital.com, capital.de*, capital.bg |
| label | L:guardian | 5 | 2 | guardian.co.uk*, guardian.ng, guardianapis.com*, guardian.co.tt, guardian.in |
| label | L:zdnet | 5 | 2 | zdnet.com*, zdnet.co.kr, zdnet.fr*, zdnet.co.uk, zdnet.de |
| label | L:1337x | 4 | 2 | 1337x.to*, 1337x.la, 1337x.st*, 1337x.pro |
| label | L:geo | 4 | 2 | geo.io, geo.de*, geo.tv, geo.fr* |
| label | L:harpersbazaar | 4 | 2 | harpersbazaar.com*, harpersbazaar.de*, harpersbazaar.co.kr, harpersbazaar.gr |
| label | L:mega | 4 | 2 | mega.co.nz, mega.nz*, mega.io*, mega.cl |
| label | L:reuters | 4 | 2 | reuters.com*, reutersmedia.net, reuters.tv, reuters.co.uk* |
| label | L:thesun | 4 | 2 | thesun.co.uk*, thesun.ie*, thesun.ng, thesun.my |
| label | L:bbc | 3 | 2 | bbc.com*, bbc.co.uk*, bbc.in |
| label | L:elpais | 3 | 2 | elpais.com*, elpais.com.uy*, elpais.com.co |
| label | L:femina | 3 | 2 | femina.hu*, femina.mk, femina.fr* |
| label | L:gala | 3 | 2 | gala.de*, gala.fr*, gala.com |
| label | L:glamour | 3 | 2 | glamour.com*, glamour.de*, glamour.hu |
| label | L:instyle | 3 | 2 | instyle.com*, instyle.de*, instyle.es |
| label | L:moz | 3 | 2 | moz.com*, moz.de*, moz.gov.ua |
| label | L:ndtv | 3 | 2 | ndtv.com*, ndtv.in*, ndtvimg.com |
| label | L:savefrom | 3 | 2 | savefrom.net*, savefrom.co.id, savefrom.app* |
| label | L:stripchat | 19 | 1 | stripchat.com*, stripchat.mov, stripchat.webcam, stripchat.run, stripchat.porn, stripchat.io, stripchat.cam, stripchat.org, stripchat.global, stripchat.be, stripchat.vision, stripchat.dad, stripchat.dk, stripchat.cx, stripchat.direct, stripchat.nexus, stripchat.express, stripchat.care, stripchat.app |
| label | L:autoscout24 | 12 | 1 | autoscout24.de, autoscout24.it, autoscout24.com, autoscout24.be, autoscout24.ch, autoscout24.net, autoscout24.nl, autoscout24.at, autoscout24.fr, autoscout24.es*, autoscout24.ro, autoscout24.hr |
| label | L:shopee | 12 | 1 | shopee.co.id, shopee.com.br, shopee.vn, shopee.ph, shopee.co.th, shopee.tw, shopee.sg, shopee.com.my, shopee.io, shopee.com*, shopee.cn, shopee.com.mx |
| label | L:xvideos | 11 | 1 | xvideos.com*, xvideos.es, xvideos.tv.br, xvideos.net, xvideos.blog.br, xvideos.red, xvideos.tube, xvideos.gratis, xvideos.green, xvideos.blog, xvideos.party |
| label | L:abc | 10 | 1 | abc.net.au, abc.es*, abc.com, abc.cl, abc.xyz, abc.com.py, abc.gob.ar, abc.gov.ar, abc.gov.in, abc.org |
| label | L:radio | 10 | 1 | radio.fm, radio.am, radio.cz, radio.garden, radio.com, radio.co, radio.net*, radio.de, radio.co.ma, radio.or.ke |
| label | L:metro | 9 | 1 | metro.co.uk*, metro.net, metro.de, metro.ca, metro.us, metroimg.com, metro.ed.jp, metro.pe, metro.info |
| label | L:nu | 9 | 1 | nu.nl*, nu.or.id, nu.com.mx, nu.com.co, nu.international, nu.edu, nu.edu.kz, nu.edu.pk, nu.ac.bd |
| label | L:sony | 9 | 1 | sony.com*, sony.tv, sony.net, sony.jp, sony.co.jp, sony.co.uk, sony.de, sony.co.in, sony.fr |
| label | L:bt | 8 | 1 | bt.dk*, bt.co, bt.com, bt.com.ve, bt.net, bt.cn, bt.no, bt.se |
| label | L:health | 8 | 1 | health.mil, health.com*, health.gov, health.gov.au, health.org.uk, health.wa.gov.au, health.gov.il, health.kr |
| label | L:in | 8 | 1 | in.net, in.gov, in.gr, in.gov.br, in.game, in.com*, incdn.pl, in.canon |
| label | L:nationalgeographic | 8 | 1 | nationalgeographic.com, nationalgeographic.org, nationalgeographic.com.es, nationalgeographic.de, nationalgeographic.fr*, nationalgeographic.co.uk, nationalgeographic.es, nationalgeographic.pt |
| label | L:public | 8 | 1 | public.lu, public.express, public.gr, public.law, public.fr*, public.com, public.app, public.cat |
| label | L:vk | 8 | 1 | vk.ru, vk.com*, vk.me, vk.cc, vk.team, vk.company, vk.se, vk.link |
| label | L:xnxx | 8 | 1 | xnxx.com*, xnxx.tv, xnxx.health, xnxx.es, xnxx.place, xnxx.dev, xnxx.gold, xnxx.xxx |
| label | L:app | 7 | 1 | app.link, app.google, appmedia.jp, app.com*, app.delivery, app.com.pk, app.net |
| label | L:fr | 7 | 1 | fr.de*, fr.ru, fr.im, fr.st, fr.nf, fr.ch, fr.gd |
| label | L:telecom | 7 | 1 | telecom.kz, telecom.net.ar, telecom.sk, telecom.by, telecom.com.co, telecom.com.ar*, telecom.net.et |
| label | L:wp | 7 | 1 | wp.com, wp.pl, wp.me, wpcdn.pl, wp.mil.pl, wp.de*, wpimg.pl |
| label | L:cas | 6 | 1 | cas.cn, cas.cz, cas.sk*, cas.org, cas.ai, cas.go.jp |
| label | L:telegram | 6 | 1 | telegram.org, telegram.me, telegram.im, telegram.com*, telegram.dog, telegram.hr |
| label | L:about | 5 | 1 | about.com*, about.me, about.google, aboutstatic.com, about.youtube |
| label | L:dn | 5 | 1 | dn.se*, dn.pt, dn.no, dn.com, dn.net |
| label | L:dnevnik | 5 | 1 | dnevnik.ru, dnevnik.hr, dnevnik.si*, dnevnik.bg, dnevnik.rs |
| label | L:edna | 5 | 1 | edna.ru, edna.id, edna.io, edna.cz, edna.bg* |
| label | L:focus | 5 | 1 | focus.de*, focus.cn, focus.ua, focus.it, focus.bg |
| label | L:football | 5 | 1 | football.com, football.ua, football.london*, football.ch, football.org.il |
| label | L:gazeta | 5 | 1 | gazeta.pl*, gazeta.ru, gazeta.uz, gazeta.press, gazeta.ua |
| label | L:naver | 5 | 1 | naver.com*, naver.jp, naver.net, naver.me, navercdn.com |
| label | L:nova | 5 | 1 | nova.cz, nova.rs, nova.bg*, nova.edu, nova.xyz |
| label | L:omegle | 5 | 1 | omegle.com*, omegle.cc, omegle.fun, omegle.life, omegle.online |
| label | L:pornhub | 5 | 1 | pornhub.com*, pornhub.org, pornhub.blog, pornhub.xxx, pornhub.work |
| label | L:sports | 5 | 1 | sports.ru, sports.kz, sports.fr*, sports.uz, sports.bet.ar |
| label | L:tn | 5 | 1 | tn.gov, tn.gov.in, tn.com.ar*, tn.edu.tw, tn.ru |
| label | L:wa | 5 | 1 | wa.me, wa.link, wa.gov, wa.de*, wa.co.za |
| label | L:24 | 4 | 1 | 24.hu*, 24.kg, 24.in-addr.arpa, 24.kz |
| label | L:ad | 4 | 1 | ad.nl*, ad.gt, ad.global, admedia.com |
| label | L:avito | 4 | 1 | avito.ru*, avito.st, avito.ma, avito.com |
| label | L:bd | 4 | 1 | bdstatic.com, bdimg.com, bd.nl*, bd.com |
| label | L:eurogamer | 4 | 1 | eurogamer.net*, eurogamer.de, eurogamer.pt, eurogamer.pl |
| label | L:flow | 4 | 1 | flow.com.ar*, flow.com, flow.cl, flow.page |
| label | L:ft | 4 | 1 | ft.com*, ftstatic.com, ftcdn.net, ft.dk |
| label | L:ga | 4 | 1 | ga.gov, ga.de*, ga.gov.au, ga.com |
| label | L:hs | 4 | 1 | hs.fi*, hsmedia.ru, hscdn.com, hs.edu.tw |
| label | L:is | 4 | 1 | is.gd, is.fi*, is.co.za, ismedia.jp |
| label | L:lifehacker | 4 | 1 | lifehacker.com*, lifehacker.ru, lifehacker.jp, lifehacker.com.au |
| label | L:nrc | 4 | 1 | nrc.nl*, nrc.gov, nrc.ca, nrc.no |
| label | L:ntv | 4 | 1 | ntv.co.jp*, ntv.ru, ntv.io, ntv.com.tr |
| label | L:people | 4 | 1 | people.com*, people.com.cn, people.cn, people.inc |
| label | L:pnp | 4 | 1 | pnp.de*, pnp.ru, pnp.co.za, pnp.gov.ph |
| label | L:prima | 4 | 1 | primamedia.ru, prima.com.ar, prima.co.uk*, prima.it |
| label | L:schibsted | 4 | 1 | schibsted.io, schibsted.com*, schibsted.media, schibsted.tech |
| label | L:speedtest | 4 | 1 | speedtest.net*, speedtest.pl, speedtest.cn, speedtest.org |
| label | L:sr | 4 | 1 | sr.ht, sr.se, sr.de*, srcdn.com |
| label | L:stackoverflow | 4 | 1 | stackoverflow.com*, stackoverflow.co, stackoverflow.blog, stackoverflow.tech |
| label | L:standard | 4 | 1 | standard.co.uk*, standardmedia.co.ke, standard.net, standard.com |
| label | L:thepiratebay | 4 | 1 | thepiratebay.org*, thepiratebay.party, thepiratebay.bond, thepiratebay.se |
| label | L:turbo | 4 | 1 | turbo.az, turbo.cr, turboimg.net, turbo.fr* |
| label | L:uol | 4 | 1 | uol.com.br*, uol.com, uol.de, uol.edu.pk |
| label | L:xhamster | 4 | 1 | xhamster.com*, xhamster.desi, xhamster.best, xhamster.world |
| label | L:z-lib | 4 | 1 | z-lib.sk, z-lib.fm, z-lib.id*, z-lib.gd |
| label | L:afp | 3 | 1 | afp.com*, afp.ai, afp.gov.au |
| label | L:agriculture | 3 | 1 | agriculture.gov.au, agriculture.com*, agriculture.gov.ie |
| label | L:autonews | 3 | 1 | autonews.com, autonews.ru, autonews.fr* |
| label | L:band | 3 | 1 | band.us*, band.com.br, band.link |
| label | L:beeg | 3 | 1 | beeg.porn, beeg.com*, beeg.ltd |
| label | L:br | 3 | 1 | br.de*, br.com, brcdn.com |
| label | L:canalplus | 3 | 1 | canalplus.com*, canalplus.pro, canalplus.fr |
| label | L:dailynews | 3 | 1 | dailynews.com*, dailynews.co.th, dailynews.lk |
| label | L:di | 3 | 1 | di.se*, di.gov.eg, di.fm |
| label | L:dna | 3 | 1 | dnacdn.net, dna.fr*, dna.fi |
| label | L:dw | 3 | 1 | dw.com*, dwcdn.net, dw.de |
| label | L:ed | 3 | 1 | ed.gov, ed.ac.uk, ed.nl* |
| label | L:efe | 3 | 1 | efe.com*, efe.com.pe, efe.cl |
| label | L:elcomercio | 3 | 1 | elcomercio.pe, elcomercio.com, elcomercio.es* |
| label | L:finance | 3 | 1 | finance.ua, finance.si*, finance.gov.bd |
| label | L:holidaycheck | 3 | 1 | holidaycheck.de, holidaycheck.com*, holidaycheck.at |
| label | L:ideal | 3 | 1 | idealmedia.io, ideal.nl, ideal.es* |
| label | L:ig | 3 | 1 | ig.com, ig.com.br*, ig.me |
| label | L:ign | 3 | 1 | ign.com*, ign.fr, ign.es |
| label | L:insider | 3 | 1 | insider.com*, insidermedia.com, insider.in |
| label | L:kik | 3 | 1 | kik.com*, kik.de, kik.gov.tr |
| label | L:lc | 3 | 1 | lc.chat, lc.nl*, lc.cx |
| label | L:mirror | 3 | 1 | mirror.co.uk*, mirrormedia.mg, mirror.xyz |
| label | L:mk | 3 | 1 | mk.ru, mk.co.kr*, mk.de |
| label | L:newsweek | 3 | 1 | newsweek.com, newsweek.pl*, newsweek.ro |
| label | L:nlc | 3 | 1 | nlc.hu*, nlc.cn, nlc.org |
| label | L:omni | 3 | 1 | omni.ru, omni.se*, omni.cafe |
| label | L:planeta | 3 | 1 | planeta.ru, planeta.pl*, planeta.tc |
| label | L:polygon | 3 | 1 | polygon.com*, polygon.technology, polygon.io |
| label | L:pornpics | 3 | 1 | pornpics.com*, pornpics.de, pornpics.vip |
| label | L:presstv | 3 | 1 | presstv.ir, presstv.com*, presstv.co.uk |
| label | L:realtor | 3 | 1 | realtor.com*, realtor.ca, realtor.org |
| label | L:redtube | 3 | 1 | redtube.com*, redtube.com.br, redtube.net |
| label | L:richmond | 3 | 1 | richmond.edu, richmond.com*, richmond.ca |
| label | L:rutracker | 3 | 1 | rutracker.org*, rutracker.net, rutracker.cc |
| label | L:syracuse | 3 | 1 | syracuse.com*, syracuse.edu, syracuse.cloud |
| label | L:taobao | 3 | 1 | taobao.com*, taobao.org, taobaocdn.com |
| label | L:tbs | 3 | 1 | tbs.co.jp*, tbs.com, tbs.toys |
| label | L:thenational | 3 | 1 | thenational.ae, thenational.scot*, thenational.academy |
| label | L:thestar | 3 | 1 | thestar.com*, thestar.com.my, thestar.co.uk |
| label | L:toronto | 3 | 1 | toronto.ca, toronto.edu, toronto.com* |
| label | L:tube8 | 3 | 1 | tube8.fr, tube8.com*, tube8.es |
| label | L:vesti | 3 | 1 | vesti.ru, vesti.kz, vesti.bg* |
| label | L:1up | 2 | 1 | 1up.com*, 1up.game |
| label | L:47news | 2 | 1 | 47news.jp*, 47news.ru |
| label | L:9news | 2 | 1 | 9news.com, 9news.com.au* |
| label | L:amica | 2 | 1 | amica.it*, amica.com |
| label | L:antena3 | 2 | 1 | antena3.ro, antena3.com* |
| label | L:ap | 2 | 1 | ap.org*, ap.gov.in |
| label | L:ard | 2 | 1 | ard.de*, ard.fr |
| label | L:arstechnica | 2 | 1 | arstechnica.com*, arstechnica.net |
| label | L:arte | 2 | 1 | arte.tv*, arte.it |
| label | L:as | 2 | 1 | as.com*, as.me |
| label | L:autobild | 2 | 1 | autobild.de, autobild.es* |
| label | L:autojournal | 2 | 1 | autojournal.fr*, autojournal.cz |
| label | L:bhaskar | 2 | 1 | bhaskar.com*, bhaskarassets.com |
| label | L:bild | 2 | 1 | bild.de*, bildstatic.de |
| label | L:brazzers | 2 | 1 | brazzers.com*, brazzers.xxx |
| label | L:cam4 | 2 | 1 | cam4.com*, cam4.eu |
| label | L:canada | 2 | 1 | canada.ca, canada.com* |
| label | L:centrum | 2 | 1 | centrum.cz, centrum.sk* |
| label | L:chosun | 2 | 1 | chosun.com*, chosun.ac.kr |
| label | L:citynews | 2 | 1 | citynews.ca*, citynews.ovh |
| label | L:commentcamarche | 2 | 1 | commentcamarche.net*, commentcamarche.com |
| label | L:dailypost | 2 | 1 | dailypost.ng*, dailypost.co.uk |
| label | L:dailystar | 2 | 1 | dailystar.co.uk*, dailystar.com.lb |
| label | L:deejay | 2 | 1 | deejay.it*, deejay.de |
| label | L:delo | 2 | 1 | delo.si, delo.ua* |
| label | L:digitalspy | 2 | 1 | digitalspy.com*, digitalspy.co.uk |
| label | L:dispatch | 2 | 1 | dispatch.com*, dispatch.me |
| label | L:donga | 2 | 1 | donga.com*, donga.ac.kr |
| label | L:dowjones | 2 | 1 | dowjones.io, dowjones.com* |
| label | L:drtuber | 2 | 1 | drtuber.com*, drtuber.desi |
| label | L:dyn | 2 | 1 | dyn.com, dyn.sport* |
| label | L:eiu | 2 | 1 | eiu.com*, eiu.edu |
| label | L:eldia | 2 | 1 | eldia.com, eldia.es* |
| label | L:eleconomista | 2 | 1 | eleconomista.es, eleconomista.com.mx* |
| label | L:expansion | 2 | 1 | expansion.com*, expansion.mx |
| label | L:farsnews | 2 | 1 | farsnews.ir, farsnews.com* |
| label | L:fastpeoplesearch | 2 | 1 | fastpeoplesearch.com*, fastpeoplesearch.io |
| label | L:fnp | 2 | 1 | fnp.com, fnp.de* |
| label | L:football365 | 2 | 1 | football365.com, football365.fr* |
| label | L:foxsports | 2 | 1 | foxsports.com, foxsports.com.au* |
| label | L:france | 2 | 1 | france.tv*, france.fr |
| label | L:fupa | 2 | 1 | fupa.net*, fupa.dev |
| label | L:futurezone | 2 | 1 | futurezone.at, futurezone.de* |
| label | L:gazzetta | 2 | 1 | gazzetta.it*, gazzetta.gr |
| label | L:giants | 2 | 1 | giants.com, giants.jp* |
| label | L:globo | 2 | 1 | globo.com*, globo.io |
| label | L:gloria | 2 | 1 | gloria.tv, gloria.hr* |
| label | L:gong | 2 | 1 | gong.io, gong.bg* |
| label | L:grazia | 2 | 1 | grazia.it, grazia.fr* |
| label | L:grip | 2 | 1 | grip.security*, grip.events |
| label | L:gva | 2 | 1 | gva.es, gva.be* |
| label | L:heraldonline | 2 | 1 | heraldonline.co.zw, heraldonline.com* |
| label | L:hoy | 2 | 1 | hoy.es*, hoy.com.do |
| label | L:hr | 2 | 1 | hr.com, hr.de* |
| label | L:inews | 2 | 1 | inews.co.uk*, inews.id |
| label | L:ironman | 2 | 1 | ironman.com*, ironman.ru |
| label | L:iza | 2 | 1 | iza.org, iza.ne.jp* |
| label | L:kansas | 2 | 1 | kansas.com*, kansas.gov |
| label | L:kbs | 2 | 1 | kbs.co.kr*, kbs.gov.tr |
| label | L:kentucky | 2 | 1 | kentucky.com*, kentucky.gov |
| label | L:la | 2 | 1 | la.lv*, la.gov |
| label | L:lamoda | 2 | 1 | lamoda.ru, lamoda.pl* |
| label | L:larazon | 2 | 1 | larazon.es*, larazon.bo |
| label | L:larioja | 2 | 1 | larioja.com*, larioja.org |
| label | L:lexpress | 2 | 1 | lexpress.fr*, lexpress.mu |
| label | L:linternaute | 2 | 1 | linternaute.com*, linternaute.fr |
| label | L:mailplus | 2 | 1 | mailplus.co.uk*, mailplus.nl |
| label | L:marianne | 2 | 1 | marianne.net*, marianne.cz |
| label | L:mediacorp | 2 | 1 | mediacorp.sg*, mediacorp.fyi |
| label | L:merkur | 2 | 1 | merkur.de*, merkur.si |
| label | L:moto | 2 | 1 | moto.it, moto.pl* |
| label | L:mz | 2 | 1 | mzstatic.com, mz.de* |
| label | L:newsday | 2 | 1 | newsday.com*, newsday.co.za |
| label | L:newyorker | 2 | 1 | newyorker.com*, newyorker.de |
| label | L:nin | 2 | 1 | nin.com, nin.rs* |
| label | L:nine | 2 | 1 | nine.com.au*, nine.ch |
| label | L:nj | 2 | 1 | nj.gov, nj.com* |
| label | L:nola | 2 | 1 | nola.com*, nola.gov |
| label | L:oggi | 2 | 1 | oggi.it*, oggi.jp |
| label | L:pagseguro | 2 | 1 | pagseguro.com.br*, pagseguro.uol |
| label | L:parismatch | 2 | 1 | parismatch.com*, parismatch.be |
| label | L:pb | 2 | 1 | pb.com, pb.pl* |
| label | L:personal | 2 | 1 | personal.com.ar*, personal.net.py |
| label | L:pinduoduo | 2 | 1 | pinduoduo.com*, pinduoduo.net |
| label | L:playboy | 2 | 1 | playboy.com, playboy.de* |
| label | L:pmc | 2 | 1 | pmc.com*, pmc.gov.au |
| label | L:pnj | 2 | 1 | pnj.com*, pnj.com.vn |
| label | L:porn | 2 | 1 | porn.com*, porn.biz |
| label | L:pornhd | 2 | 1 | pornhd.com*, pornhd.cc |
| label | L:prensaiberica | 2 | 1 | prensaiberica.es*, prensaiberica.net |
| label | L:prisjakt | 2 | 1 | prisjakt.nu*, prisjakt.no |
| label | L:psychologies | 2 | 1 | psychologies.com*, psychologies.ru |
| label | L:qub | 2 | 1 | qub.ac.uk, qub.ca* |
| label | L:radiofrance | 2 | 1 | radiofrance.fr*, radiofrance.dev |
| label | L:rezka | 2 | 1 | rezka.ag*, rezka.fi |
| label | L:rfi | 2 | 1 | rfi.fr*, rfi.it |
| label | L:ringpublishing | 2 | 1 | ringpublishing.com*, ringpublishing.net |
| label | L:sankei | 2 | 1 | sankei.com*, sankei.co.jp |
| label | L:self | 2 | 1 | self.com*, self.inc |
| label | L:sfr | 2 | 1 | sfr.fr*, sfr.net |
| label | L:shape | 2 | 1 | shape.com*, shape.gr |
| label | L:sic | 2 | 1 | sic.gov.co, sic.pt* |
| label | L:sinoptik | 2 | 1 | sinoptik.ua, sinoptik.bg* |
| label | L:skynews | 2 | 1 | skynews.com.au*, skynews.com |
| label | L:smtp | 2 | 1 | smtp.com*, smtp.bz |
| label | L:sol | 2 | 1 | sol.no, sol.de* |
| label | L:sonymusic | 2 | 1 | sonymusic.co.jp, sonymusic.com* |
| label | L:spankbang | 2 | 1 | spankbang.com*, spankbang.party |
| label | L:stan | 2 | 1 | stan.store, stan.com.au* |
| label | L:startpage | 2 | 1 | startpage.com*, startpage.co.il |
| label | L:svd | 2 | 1 | svd.se*, svdcdn.com |
| label | L:therecord | 2 | 1 | therecord.media, therecord.com* |
| label | L:threads | 2 | 1 | threads.com, threads.net* |
| label | L:timesonline | 2 | 1 | timesonline.co.uk, timesonline.com* |
| label | L:tomorrowland | 2 | 1 | tomorrowland.com*, tomorrowland.co.jp |
| label | L:toolbox | 2 | 1 | toolbox.app, toolbox.com* |
| label | L:truecaller | 2 | 1 | truecaller.com*, truecallerstatic.com |
| label | L:trust | 2 | 1 | trust.org*, trust.com |
| label | L:tsc | 2 | 1 | tsc.go.ke, tsc.ca* |
| label | L:tv | 2 | 1 | tv.com, tv.nu* |
| label | L:ugo | 2 | 1 | ugo.com*, ugo.center |
| label | L:vijesti | 2 | 1 | vijesti.me*, vijesti.ba |
| label | L:vkvideo | 2 | 1 | vkvideo.ru*, vkvideo.cloud |
| label | L:vz | 2 | 1 | vz.ru, vz.lt* |
| label | L:xing | 2 | 1 | xing.com*, xingcdn.com |
| wikidata | W:Q6426448 (Prensa Ibérica) | 5 | 4 | prensaiberica.es*, farodevigo.es*, elcorreogallego.es, regio7.cat*, laopinioncoruna.es* |
| wikidata | W:Q1309851 (Vend Marketplaces) | 4 | 3 | aftonbladet.se*, blocket.se*, avito.ma, schibsted.com* |
| wikidata | W:Q286707 (Business Insider) | 4 | 3 | businessinsider.com*, businessinsider.com.pl*, businessinsider.es*, businessinsider.nl |
| wikidata | W:Q163560 (Axel Springer SE) | 4 | 2 | bild.de*, politico.com*, axelspringer.de, spring-media.de |
| wikidata | W:Q1065024 (Hearst Communications) | 3 | 2 | fitchratings.com*, ctinsider.com*, hearst.com |
| wikidata | W:Q10954015 (Fuji Media Holdings) | 3 | 2 | fujitv.co.jp*, 1242.com*, bsfuji.tv |
| wikidata | W:Q21077 (Warner Music Group) | 3 | 2 | warnerrecords.com*, rhino.com*, subpop.com |
| wikidata | W:Q21980377 (Sci-Hub) | 3 | 2 | sci-hub.su, sci-hub.ru*, sci-hub.st* |
| wikidata | W:Q333206 (Yonhap News Agency) | 3 | 2 | yna.co.kr*, ytn.co.kr, yonhapnewstv.co.kr* |
| wikidata | W:Q908931 (Reliance Industries Limited) | 3 | 2 | firstpost.com*, ril.com, nw18.com* |
| wikidata | W:Q1359568 (Alibaba Group) | 13 | 1 | alibaba.com, taobao.com*, youku.com, tmall.com, ucweb.com, uc.cn, aliexpress.ru, lazada.com, autonavi.com, cainiao.com, alibabagroup.com, xiami.com, damai.cn |
| wikidata | W:Q931207 (Kering) | 5 | 1 | gucci.com*, balenciaga.com, ysl.com, bottegaveneta.com, alexandermcqueen.com |
| wikidata | W:Q10638912 | 4 | 1 | prisjakt.nu*, prisjakt.no, pricespy.co.uk, ledenicheur.fr |
| wikidata | W:Q126730672 (Valnet) | 3 | 1 | screenrant.com, polygon.com*, valnetinc.com |
| wikidata | W:Q127005 (Holtzbrinck Publishing Group) | 3 | 1 | zeit.de*, digital-science.com, rowohlt.de |
| wikidata | W:Q2120364 (Radio France) | 3 | 1 | franceinfo.fr, radiofrance.fr*, francebleu.fr |
| wikidata | W:Q3109084 (Grupo Planeta) | 3 | 1 | larazon.es*, casadellibro.com, planetadelibros.com |
| wikidata | W:Q762479 (Temasek Holdings) | 3 | 1 | singaporeair.com, mediacorp.sg*, mandai.com |
| wikidata | W:Q105675778 (NJJ Holding) | 2 | 1 | movistar.cl, paris-turf.com* |
| wikidata | W:Q1436777 (Sociedad Estatal de Participaciones Industriales) | 2 | 1 | efe.com*, correos.es |
| wikidata | W:Q1544126 (Grazia) | 2 | 1 | grazia.it, grazia.fr* |
| wikidata | W:Q2663746 (Canal+ S.A.) | 2 | 1 | canalplus.com*, canalplus.fr |
| wikidata | W:Q2866000 (Groupe Artémis) | 2 | 1 | christies.com*, kering.com |
| wikidata | W:Q35710 (Grupo Godó) | 2 | 1 | lavanguardia.com*, yaencontre.com |
| wikidata | W:Q38903 (Universal Music Group) | 2 | 1 | universal-music.co.jp, universalmusic.com* |
| wikidata | W:Q3946733 (San Antonio Express-News) | 2 | 1 | mysanantonio.com, expressnews.com* |
| wikidata | W:Q489247 (Naver Corporation) | 2 | 1 | naver.com*, navercorp.com |
| wikidata | W:Q55669360 (Insider Inc.) | 2 | 1 | insider.com*, morningbrew.com |
| wikidata | W:Q6917408 (Mother Nature Network) | 2 | 1 | treehugger.com*, mnn.com |
| wikidata | W:Q7119727 (Penske Media Corporation) | 2 | 1 | bgr.com, pmc.com* |
| wikidata | W:Q762287 (Psychologies) | 2 | 1 | psychologies.com*, psychologies.ru |
| wikidata | W:Q7994404 (WhitePages.com) | 2 | 1 | whitepages.com*, 411.com |

## First rule: run of 2026-11-13 (replaced)

Rule: `owner-families.md`, committed before the run. Inputs: the PSL copy `data/raw/psl-20261113` and the owners run `data/raw/wikidata-owners-20261113`, which has 375 owner batches and 33 label batches. Three transient failures (HTTP 502, 429, 502) succeeded on retry. Git keeps both `.sha256` manifests. The per-name file is `data/derived/owner-families.csv`, kept through `data/derived/owner-families.sha256`. The summary is `owner-families.csv`. `columns` and `summary` were each run twice from the stored runs, and both outputs came out byte-identical.

### Run counts

- Items 37,470; 9,836 have a truthy owner or parent (6,436 distinct owners); 1 redirected; 542 values hidden by a preferred value, 215 deprecated dropped, 21 somevalue/novalue.
- 36 names have no label (the name is a public suffix once `www.` is dropped).
- Names in a label family: 18,482 in 6,658 families. Names in a Wikidata family: 7,782 in 1,460 families.

### Block share, per name and per family

Per name, 1,692 of 100,000 names are refused (1.69%). Per unit, with each family counted once (`owner-families.csv`):

| view | large families | units | refused if any | refused if all | mean |
|---|---|---|---|---|---|
| label | kept | 88,176 | 1.77% | 1.47% | 1.59% |
| label | dissolved | 88,482 | 1.76% | 1.46% | 1.59% |
| wikidata | kept | 93,678 | 1.11% | 1.04% | 1.08% |
| wikidata | dissolved | 96,584 | 1.46% | 1.39% | 1.43% |
| combined | kept | 82,401 | 1.10% | 0.88% | 0.98% |
| combined | dissolved | 86,167 | 1.56% | 1.25% | 1.38% |

The Wikidata "kept" rows are not usable as they stand. One family of 2,726 names (BlackRock, below) holds 353 refused names and counts as one unit. With large families dissolved, the per-family share is 1.25% to 1.76% against 1.69% per name, depending on how a family counts as refused. The mean column alone runs from 1.38% to 1.59%. Families that refuse together are many, but most are small.

Split families (some names refused, some not): 265 label families and 63 Wikidata families with large families kept. All are listed at the end. Families where every name is refused: 33 label, 47 Wikidata.

### The 50 largest families, read by hand

False merges are recorded here, not patched.

- **Clear false merges (8).**
  - `W:Q219635` BlackRock (2,726). Shareholder P127 values on listed companies, chained through list names. It joins Google, Meta, Microsoft, Apple, `mail.ru`, `dzen.ru` and most large news groups. This is the risk the rule names. Only 119 of the 2,726 names list BlackRock as a direct owner, and one name is BlackRock's own item. The rest join through holdings that are list names themselves, so the one-hop fetch does not stop the chaining.
  - `W:Q1775207` Amedia (51). It joins Schibsted titles (`aftonbladet.se`, `vg.no`, `finn.no`), Bonnier titles, `rbc.ru` and `dezeen.com` through shareholder chains.
  - `W:Q815352` California State University (43). It joins `ca.gov`, the University of California campuses and `crossref.org`.
  - `W:Q651410` Swiss Broadcasting Corporation (19). It joins `cbc.ca`, the French public broadcasters, `rtbf.be` and `service-public.fr`, probably through shared shareholdings such as TV5Monde.
  - `W:Q1024566` CVC Capital Partners (18). It joins `sky.com`, `petco.com`, `douglas.de` and `rac.co.uk` through private-equity holdings.
  - `L:nic` (102) and `L:dns` (36): unrelated registries and resolvers. `L:gov` (17): unrelated governments.
- **Partly false (6).**
  - `W:Q605401` Condé Nast (28, 27 refused). The Advance titles are right. `reddit.com` joins through a direct truthy P127 Condé Nast on its item (Q1136), a stale ownership statement.
  - `W:Q48525` United States federal government (132). It includes `arxiv.org` and `cornell.edu` through a chain.
  - `W:Q280413` CNRS (40). It includes joint-unit universities.
  - `W:Q35572` UEFA (30). It includes `fifa.com`, `ussoccer.com` and `cbf.com.br`.
  - `W:Q1769657` Norwegian Ministry of Education (18). It includes `hi.is`, `csc.fi` and `nordu.net`.
  - `W:Q127005` Holtzbrinck (27). Mostly right (Springer Nature, Zeit, Tagesspiegel, gutefrage), but `radiotimes.com` looks wrong.
- **State owners (6).** These families are correct as Wikidata states them, but the owner is a state, not a company: the Indonesian, Russian and Swedish education ministries, the Cabinet of Japan, the Australian Government and the Executive Yuan. Their refusal share is 0.
- **Correct, or plausible as stated (30).**
  - Label families of one brand under many endings: `google` (206, with `googleapis`/`googleusercontent` through the pattern), `flashscore`, `blogspot`, `decathlon`, `tripadvisor`, `skyscanner`, `amazon`, `vinted`, `zalando`, `jysk`, `ticketmaster`, `airbnb`, `transfermarkt` (23 of 24 refused), `ebay` (with `ebayimg`, `ebaystatic`, `ebaycdn`), `locanto`, `adidas`, `pinterest`, `lidl`, `stripchat` (only `.com` refused), `yandex`, `espn`, `gettyimages`, `vodafone`, `notino`, `zomato`, `freelancer`.
  - Wikidata families: `W:Q126730672` Valnet (23). `W:Q5275861` Digital First Media (23, 21 refused). `W:Q1065` United Nations (35). `W:Q2941497` Adeo (17): the Mulliez holdings, with `decathlon.com` and `boulanger.com`.

Of the 50, 14 are wholly or partly false merges (8 clear, 6 partly). Every large family (more than 50 names) except `L:google` is among them: BlackRock, the United States federal government, Amedia and `L:nic`. Wikidata families should be read with large families dissolved. A next rule could drop P127 values whose owner is an asset manager or a state, but that choice is the maintainer's and is not made here. Label families fail mainly on generic labels (`nic`, `dns`, `gov`, and among the split families `news`, `sport`, `abc`, `ok`, `metro`), as the rule expected.
