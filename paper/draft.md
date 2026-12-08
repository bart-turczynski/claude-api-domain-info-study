---
title: "What Claude will not fetch: the `https://api.anthropic.com/api/web/domain_info` blocklist across the Tranco top 100k"
author:
  - "Bart Turczynski^[Independent researcher, [turczynski.pl](https://turczynski.pl). [ORCID](https://orcid.org/0000-0002-8788-7980). Contact: [bartek@turczynski.pl](mailto:bartek@turczynski.pl).]"
subject: "A measurement of which domains in the Tranco top 100k Anthropic's domain_info endpoint refuses to let Claude fetch, and what those domains have in common."
keywords:
  - Claude
  - Anthropic
  - domain_info
  - blocklist
  - AI web access
  - web measurement
  - Tranco
  - robots.txt
  - news publishers
  - AI content licensing
lang: en-US
contact: bartek@turczynski.pl
rights: "Creative Commons Attribution [4.0]{.lit} International (CC BY [4.0]{.lit})"
license-url: "[https://creativecommons.org/licenses/by/4.0/]{.lit}"
---

<!--
How to read the source of this draft:
- [value]{c=ID} tags a number with its row in paper/claims.csv; `python3 -I scripts/paper_numbers.py --list`
  lists every tagged number with its source and output.
- [[PLACEHOLDER ID: ...]] marks a result still to come.
- Every count is on the full 100k; until the final pass most counts left out the reference sample.
-->

## Abstract

When Claude's web tools are asked to read a page, the hostname is first checked against a blocklist that
Anthropic maintains but does not publish, and a listed hostname is refused. The endpoint behind the
check, `domain_info`, can be queried. This study asked it once about every domain in the Tranco top
[100,000]{c=F01}, on 2026-11-12/13: [1,692]{c=F01} ([1.69%]{c=F01}) were refused. On the hostnames
tested, the API, claude.ai, the desktop app and Claude Code apply the same blocklist, and an entry covers
a hostname and its subdomains. Refusals are mostly news and media: domains that metadata marks as
news-like are [6%]{c=W01} of the top 100k but [64%]{c=W01} of the refusals. Popular domains are refused
more often, among news-like domains and the rest alike. Universities and government sites are almost
never refused, and gambling sites show no excess. Circumvention, piracy and adult sites are refused above
expectation but mostly allowed. The country and EU comparisons are exploratory: Germany and France are
above expectation and China and Russia below it; the excesses of the United Kingdom and Poland rest
largely on a few media groups. Refusal is associated with other signs that a site restricts AI access,
such as robots.txt rules against Anthropic's bots and Common Crawl opt-outs. But the blocklist does not
simply reproduce robots.txt: some listed sites do not disallow those bots, and many sites that do are not
listed. Among owners with no recorded lawsuit, sites covered by content deals with other AI developers
are refused more often than comparable sites, but the deal records were not collected independently of
the refusals, and for large owners the deal cannot be separated from size. Lawsuits against other AI
developers give no clear result. The results are associations and do not show why a site is listed.

## Introduction

Claude can read web pages on claude.ai, in its desktop app, through the API and in Claude Code. In the
tests used here, all four checked the hostname against a blocklist before fetching a page. Anthropic
maintains this blocklist but does not publish it. If a hostname is on it, the request is refused, whether
or not the page is open to everyone else. This affects anyone who asks Claude about a page on a listed
site, on any of these surfaces, and the owners of those sites.

Lookups go through an unauthenticated endpoint, `domain_info`, one hostname at a time. This study queried
it at `https://api.anthropic.com/api/web/domain_info` for the Tranco top [100,000]{c=F01} (list PY2NJ,
created 2026-11-11), once per domain, and kept every answer: [98,308]{c=F01} allowed and [1,692]{c=F01}
refused.

**Terms.** The endpoint takes a *hostname*, such as `www.example.com`. A *domain* in this paper is a
registrable domain: one label under a public suffix, such as `example.com` or `example.co.uk`. Suffixes
that a platform offers its customers are not counted as public, so `github.io` is itself a domain. The
Tranco list holds domains. The *blocklist* is Anthropic's. A hostname is *listed* when an entry of the
blocklist covers it, and a domain is *refused* when the endpoint answers that it may not be fetched.

**The frame.** The Tranco top 100k is the most popular part of the web. It is not the population of
blocked domains and not a sample of it, so every category finding below holds for popular sites only. The
run asked about each domain itself, such as `example.com`, and not about its subdomains. If the blocklist
holds only `news.example.com`, the run misses it. How often that happens in the top 100k is not known;
Appendix A gives a count for news sites.

**What the results can show.** The results are associations in one or a few cross-sections. They do not
show why a site is listed.

Section 1 describes how the endpoint and the blocklist behave. Section 2 asks who is refused and where.
Section 3 shows how selective the blocklist is. Section 4 relates refusal to legal and commercial ties
between publishers and AI companies. Section 5 discusses the findings and Section 6 collects the limits.
A companion paper on news publishers' AI opt-outs, with the publisher-level and owner-level detail, is in
preparation; no claim here rests on it.

### Related work

Earlier studies mostly measure the publisher's side. They repeatedly find that restrictions on AI
crawlers grew quickly from 2023, though Liu et al. [-@liu2025somesite] saw growth level off among the
most popular sites by late 2024. Where kinds of site were compared, news sites were among the most
restrictive. The figures are not comparable between studies, because they count different things.

**How many sites restrict AI crawlers.** At the end of 2023, [48%]{.lit} of the most used news sites in
ten countries blocked OpenAI's crawlers in robots.txt [@fletcher2024block]. Longpre et al.
[-@longpre2024consent] looked at the web pages behind large training corpora. In the largest domains, the
share of text under a full restriction in robots.txt rose in the year to April 2024 from under [3%]{.lit}
to between [20%]{.lit} and [33%]{.lit}, and for news sites to nearly [45%]{.lit}. In May 2025,
[60.0%]{.lit} of reputable news sites with a robots.txt file fully disallowed at least one AI agent,
against [9.1%]{.lit} of misinformation sites [@steinackerolsztyn2026misinformation]. On the web at large
the shares are lower. About [7%]{.lit} of the robots.txt files that Cui et al. [-@cui2025odyssey]
collected from the Tranco top million in April 2024 named a bot of a language model service, whether or
not they blocked it. Liu et al. found that popular sites restrict more: by October 2024, [12%]{.lit} to
[14%]{.lit} of the most popular sites fully disallowed an AI crawler by name, against [8%]{.lit} to
[10%]{.lit} of the rest of the top 100k.

**How servers and crawlers behave.** Some sites also refuse AI crawlers at the server. Liu et al.
inferred from responses to Anthropic's user-agent strings that [14%]{.lit} of the [10,000]{.lit} most
popular sites block two of its crawlers. Crawlers differ in how far they obey. ClaudeBot kept to a full
disallow in the tests of Liu et al. and of Kim et al. [-@kim2025scrapers], each on one or two sites,
while Kim et al. found that bots in general complied less with stricter rules. A block does not remove
what was already collected: [12]{.lit} of [18]{.lit} chatbots still returned content from test sites
after some had gone offline and others had disallowed all bots [@seiden2026canary].

These studies measure what sites ask of AI companies and how sites and crawlers respond. This paper
measures the other direction: a blocklist on the AI company's side that refuses hostnames before any
request reaches them. I know of no study of it beyond the two sibling projects whose runs are reused here
(Data and methods).

## Data and methods

This study is not preregistered as a whole. Two comparisons, on deals and on lawsuits, followed plans
committed before their results. The rest is descriptive or exploratory, and some of it was added after
results had been seen. @tbl:status says which is which. File paths below are in the study's repository.

### Endpoint answers

**The main run.** The main evidence is one stored run, `domaininfo-tranco-PY2NJ`, which asked
`domain_info` about each of the Tranco top [100,000]{c=F01} once on 2026-11-12/13. Tranco is a ranking of
popular sites made for research [@lepochat2019tranco]; the study uses list PY2NJ [@tranco2026py2nj]. A
domain is refused when the endpoint answers `can_fetch: false` and allowed when it answers `true`.

The requests went to `https://api.anthropic.com/api/web/domain_info`, the address that Claude Code calls
before a fetch [@anthropic2026claudecode]. A public issue of 2025-08-20 had reported the same kind of
request from Claude Code to the `claude.ai` hostname [@iwinux2025domaininfo].

**What Anthropic says about it.** Anthropic's documentation says that WebFetch in Claude Code checks the
hostname "against a safety blocklist maintained by Anthropic" [@anthropic2026datausage]. It does not say
what "safety" covers. Protection from harmful sites does not describe most of what is refused in the top
100k: the refusals are mostly news and media, and the few malware and phishing domains in it show no
excess beyond chance, in a weak test (Section 2).

**Pacing.** The run sent one request at a time, with a random wait of [0.4 to 1.0]{c=M01} seconds
between requests and a user agent that named the study and gave a contact address on the web. It was
set to wait when told to slow down, to try a domain up to [3]{c=M01} times after a server error or a
failed connection, and to pause after [5]{c=M01} rate-limit answers or [20]{c=M01} failed requests in a
row (`config/domaininfo.dcf`). None of these rules was needed: every request was answered, and no domain
was asked twice (`study/snapshot-stability.md`).

**Other runs.** Two sibling projects by the same author asked the same endpoint on other frames and
dates. Each is called here by the name of its public archive: agent-view-study [@turczynski2026agentview]
on the Tranco top [3,000]{c=H01} plus hand-picked hostnames, asked through claude.ai (2026-10-31), and
news-ai-access-study [@turczynski2026newsaccess] on the domains of news publishers (2026-11-10/11) and on
a published list of news sites (2026-11-25). The first archive also holds the behavior tests, the
category samples and the robots.txt comparison; the second also holds a test of how news sites answer a
bot. No new calls were made for this paper.

**Behavior tests.** Section 1 rests on agent-view-study's lab tests (2026-10-31 to 2026-12-04): small
numbers of hostnames fetched through the API, claude.ai, the desktop app and Claude Code, with listed and
unlisted hostnames, redirects and malformed input, and in Claude Code with its check of the blocklist on
and off.

### What is known about each site

@tbl:sources lists the sources. They were matched to the domains in different ways. For Wikidata and
Curlie, an entry counts only if its address is the site itself, with or without `www.`, not a single page
or a subdomain. CrUX reports hostnames, and each one counts toward the Tranco domain it belongs to, so
`news.example.com` counts for `example.com`. UT1 hostnames and USTR domains were cut to their registrable
domain with the Public Suffix List [@mozilla2026psl]. The Common Crawl ledger was matched by exact
hostname, after removing the scheme, `www.` and any path. The lawsuit and deal records, compiled for this
study, give each site by its registrable domain. Several sources are dated after the run (Section 6).

| Source | Date | Coverage | Stands for |
|:------------------------------|:---------------|:----------------------|:----------------------|
| Wikidata, official websites [@wikidata2026dump] | 2026-11-09 | [29,472]{c=M02} domains | Which item describes the site |
| Wikidata, item facts [@wikidata2026wdqs] | 2026-11-14 | The items matched above | Site type, headquarters country |
| Wikidata, parent organizations [@wikidata2026wdqs] | 2026-11-13; which parents are states, 2026-11-14 | Items from an earlier match, of 2026-11-13 | Owner families |
| Wikidata, book services and lyrics sites | 2026-12-04, on the dump of 2026-11-23 | Items of these types with an official website | Shadow libraries, lyrics sites, lawful book services |
| Curlie directory [@curlie2026directory] | 2026-02-02 | [23,590]{c=M02} domains | Site type |
| Chrome UX Report (CrUX) [@google2026crux] | October 2026 | [78,376]{c=M02} domains | Countries where the site ranks best |
| UT1 lists [@prigent2026ut1] | 2026-12-03 | [69]{c=M05} categories | Security, adult, gambling and other categories |
| USTR Notorious Markets [@ustr2022review2021; @ustr2023review2022; @ustr2024review2023; @ustr2025review2024; @ustr2026review2025] | Reviews of 2021 to 2025 | [155]{c=H07} listed domains, [31]{c=H07} in the 100k | Right holders' allegations |
| Common Crawl opt-out ledger [@commoncrawl2026optout] | 2026-12-02 | [837]{c=L05} domains | Requests to remove a site from Common Crawl |
| AI lawsuits, desk census for this study | 2026-12-04 | [113]{c=M14} cases | Owners that sued an AI developer |
| Publisher and AI deals, desk census for this study | 2026-12-05 | [360]{c=M13} deals, [31]{c=M13} AI companies | Announced deals, not verified contracts |

Table: Sources used to describe the sites. Coverage counts domains in the top 100k unless it says otherwise. {#tbl:sources}

**News-like.** A domain is news-like if a Wikidata type of its item is a news or media type (newspaper,
magazine, broadcaster, news agency and similar), or if Curlie lists the site in a news category. No
model is involved. The signal marks [6,101]{c=M03} domains (`scripts/news_like.py`).

**Country.** A domain gets a country in three separate ways:

- *ccTLD*: the domain's country-code top-level domain, leaving out ccTLDs that are sold as generic
  ([28,284]{c=M10} domains).
- *Wikidata headquarters*: the country of the headquarters, or the item's country if it gives none, and
  only when there is a single country ([23,502]{c=M10} domains).
- *CrUX audience*: the country where the site reaches its best popularity bucket, only when there is a
  single such country ([46,726]{c=M10} domains). This rule is crude: a global site can rank best in one
  small country.

The three overlap and are not independent tests.

**Owners.** Domains belong to one Wikidata family when their items share an immediate parent
organization; parents that are states are dropped. Domains with the same label under different public
suffixes, such as `vogue.com` and `vogue.pl`, form a label family (`study/owner-families.md`). Section 3
gives the refusal share of families as a range: one end counts a family as refused if any of its domains
is, the other only if all are.

### Expected refusals among similar domains

Most comparisons set the refusals observed in a group against an expected count. Each domain in the group
gets the refusal rate of similar domains, and these rates are added up. A ratio of observed to expected
above [1]{.lit} means more refusals than similar domains would have. Domains are grouped by popularity in
four rank bands ([1-1k]{c=M04}, [1k-10k]{c=M04}, [10k-50k]{c=M04} and [50k-100k]{c=M04}). The comparisons
differ in what "similar" means:

- **Rank band only**, over the whole Tranco list: the USTR domains and the hostname-only security domains
  in Appendix B.
- **Rank band and news-like status**, over the whole Tranco list: the UT1 categories, countries, the EU,
  the adjusted Common Crawl figure and the earlier deal ledger in Appendix C.
- **Comparison sites chosen by a plan**: the deal and lawsuit comparisons, described below.

**How to read the intervals.** The top 100k is the whole group under study, not a sample from it, so the
intervals around these ratios do not measure sampling error. They show whether a difference is larger
than chance would produce if each site were refused independently. Sites are not refused independently:
sites with one owner are often refused together. The intervals for categories and countries ignore this,
so they are probably too narrow.

**The check by whole owners.** To see how much this matters, a second analysis treats all sites of one
owner as a unit: it resamples owners instead of single sites (`study/country-explain/owner_clusters.py`).
It covers countries, the EU, categories and Common Crawl opt-outs, and was added after an outside review
of this paper. The deal and lawsuit comparisons below resample owners from the start.

The check works only where ownership is known. It is known best for owners with a deal or a lawsuit,
whose sites were mapped one by one. Other owners are known only through Wikidata and brand names, and an
owner that was missed counts as several. The intervals should therefore not be compared between
countries. No refused Polish site appears in the deal and lawsuit records, so three Polish media groups
were added from Wikidata and from the coding of EU owners described below.

### The human reference sample

**Draw.** A reference sample of [400]{c=X04} domains measures what refusals are made of and how far the
news-like signal can be trusted. It was drawn at random within strata: [150]{c=M06} of the
[1,692]{c=M06} refused domains, [100]{c=M06} of the [5,025]{c=M06} allowed news-like domains, and
[150]{c=M06} of the [93,283]{c=M06} other allowed domains. The last group was split into [8]{c=M06} cells
by rank band and by whether CrUX, Wikidata or Curlie knows the domain. Each labeled domain stands for the
domains of its cell: its weight is the cell's size divided by the domains drawn from it. While the sample
was being labeled, most counts left its domains out; every count here is on the full 100k.

**Labels.** I labeled every domain by hand, mostly from its homepage, between 2026-11-24 and 2026-12-05.
The definitions were written first (`study/labels.md`); cases they did not cover were settled along the
way (`study/reference/README.md`). A news publisher is a site whose main functions include recurring,
edited coverage of current events. Magazines are other editorial sites, and broadcasters are TV and radio
sites that are not news publishers. Broadcasters were not labeled by hand but found afterwards, by a
fixed rule from Wikidata, Curlie and the homepage. "News and media" is the three together. On 2026-12-05
I labeled [50]{c=M07} of the domains again without seeing the first labels. The two passes agreed on
whether a site is a news publisher for [92%]{c=M07} of them (Cohen's kappa [0.84]{c=M07}) and on the
class of audience for [88%]{c=M07} ([0.74]{c=M07}). After [8]{c=M07} second labels, in any field, were
corrected against the written rules, I settled the [10]{c=M07} domains that still differed in some field.

**Audience groups.** I also labeled the audience each site is aimed at: one to three countries, a named
region, or a broad audience of more countries or the whole world. Appendix B groups the refused domains
of the sample by this label. *US* sites are aimed at the United States alone. *EU* sites are aimed only
at member states, or at a region that lies wholly inside the EU. *Broad* sites have a broad audience,
even if they focus on one country. All other sites, such as British ones or those aimed at both the
United States and Canada, form a fourth group that the paper does not report
(`study/news-correction.md`).

**How blind it was.** The labeling page showed no endpoint answer, no model label and none of the sources
above. But [44]{c=M08} of the domains stood beside their answer in study notes that I may have read.
Without them, no share or rate in Section 2 moves by more than [2.5]{c=M08} points.

**Estimates and intervals.** For the estimates, the refused domains are also split by the news-like
signal, which makes [11]{c=M09} strata. In each, the share of labeled domains in a group is multiplied up
to the stratum's size, and shares and rates are ratios of these totals. Each stratum gets an exact
hypergeometric interval, wide enough that all the strata a figure uses hold together at [95%]{.lit} (a
Bonferroni adjustment over [11]{c=M09} strata, or over [2]{c=M09} for a figure that reads only refused
domains). A share within an audience group needs more: in each of the [2]{c=M09} refused strata, the
group's domains of the kind in question and its other domains are bounded separately, so the adjustment
is over [4]{c=M09} totals. The reported interval runs from the lowest to the highest value these bounds
allow, so it is conservative. It covers the draw of the sample, not errors in the labels. A bootstrap was
planned first, but it would give no uncertainty at all to a stratum where no news publisher was drawn, so
it was replaced (`study/news-correction.md`).

### Site categories, USTR and Common Crawl

**UT1.** A domain is in a UT1 category when the category holds the site itself, with or without `www.`.
Domains for which the category gives only a deeper hostname are kept apart as "hostname-only", since such
a hostname is often a customer of a hosting platform. The ratios carry exact Poisson [95%]{.lit}
intervals, one category at a time. With this many categories, one interval that excludes [1]{.lit} is
weak evidence (`study/ut1-categories.md`).

**Universities and government.** These groups are domains with one of three Wikidata types (university,
public university, government agency) and domains under `.gov` or `.edu` (`scripts/news_like.py`). The
government and academic suffixes in Section 2 are `.gov` and `.edu` together with national ones, such as
`gov.uk`, `ac.uk`, `go.jp`, `gob.mx` and `edu.au`. They were found by their form, a label such as `gov`,
`gob`, `go`, `edu` or `ac` before a country code, and only those with at least [40]{c=W03} domains in the
top 100k were looked at.

**USTR.** The group is every domain that the online part of a review lists for a market, as nominated, as
a related site or as the market's own site, cut to its registrable domain. Domains only mentioned in
passing were left out, and no domain was added that a review does not give. The 2021 and 2022 reviews
were added after a first look at the answers for the later ones (`study/copyright-services.md`).

**Shadow libraries, lyrics sites and lawful book services.** These groups (Section 3, Appendix C) are
Wikidata items with an official website, as of 2026-12-04, chosen by their type or a subtype of it.
Shadow libraries are the items typed as shadow library, and lyrics sites those typed as online lyrics
database. Lawful book services are those typed as digital library, as a platform that distributes ebooks
or audiobooks, or as ebook streaming service, and not also as shadow library. "Lawful" means only that;
no service's rights were checked. Each address was cut to its registrable domain, so some answers are
about a larger site, such as a university's (`study/copyright-services.md`).

**Common Crawl.** A domain counts as opted out when the ledger lists that exact hostname; a listed
subdomain does not count for its parent domain. The comparison with all other domains is a plain share,
split by news-like status (`study/country-explain/ledger_deals.py`). A second figure takes only requests
dated on or before 2026-11-11, the day before the run, and sets them against the count expected from rank
band and news-like status (`study/country-explain/owner_clusters.py`).

### Countries and the EU

**The reporting rule.** A country can carry a claim on all domains only with at least [600]{c=M11}
domains, and a claim on news-like domains only with at least [60]{c=M11}. Within each assignment, the
country and continent figures that reach the floor get an interval for observed over expected (Byar's
approximation to the Poisson), widened by a Bonferroni adjustment for the number of such figures. Figures
on all domains and on news-like domains are adjusted separately. A country is called above or below
expectation only if the whole adjusted interval lies on that side under at least two assignments where it
reaches the floor, and no third such assignment says the opposite (`study/country-rule.md`).

**The pooled model.** The rule is silent on small countries, so a second analysis covers all of them. For
each assignment, a Poisson model takes the expected count as given and estimates one multiplier per
country. The multipliers are random effects for the continent (UN regions [@unsd2026m49], with the
Americas split in two) and for the country within it, fitted by restricted maximum likelihood
[@wood2011mgcv]. A country with few domains is pulled toward its continent. The [95%]{.lit} intervals are
pointwise, with no adjustment for the number of countries. A direction counts when the intervals of at
least two assignments exclude [1]{.lit} on the same side and none does on the other
(`study/country-pooling-model.md`). Germany, France, the United Kingdom, Poland, China and
Russia have a direction under both the rule and the model. The United States, also named in Section 2, has
none under either.

**The EU.** The EU figures add up observed and expected refusals over domains assigned to a member state,
for news-like domains and the rest, with no model (`study/country-explain/eu_news.py`). Non-EU domains
are those assigned to a country outside the EU; domains without a country are in neither group.

**Who owns the refused EU sites not marked news-like.** This question came after the EU result. It covers
the [150]{c=W14} refused EU domains that are not news-like, by ccTLD. Three models (Claude,
Codex and Gemini) each marked every domain, without seeing the others' marks, under one written rubric
(`study/country-explain/eu-owner-rubric.md`). The only sources were extracts of saved copies of the
site's own pages and Wikidata: the site's item and one step to a company named there or on the pages.
Claude had prepared these extracts, so it had seen more of some pages than the other two. The pages were
fetched in line with robots.txt, and the copies are not published.

A domain is *tied* if a source states a tie to a publishing or broadcasting group: owned, part-owned,
operated, licensed or a brand of it. The size of the share was not assessed. Otherwise it is marked *no
tie found*, which does not mean that there is none, or *unresolved*. A mark on which all three models
agree is final, and I settled the rest. Agreement between models is not proof: all three read the same
pages and can miss the same tie.

The models agreed on [138]{c=W16b} domains and I settled [12]{c=W16b}, on rulings that Claude proposed
after the marks were seen (`study/country-explain/eu-outside-news.md`). In the end [96]{c=W16} domains
were tied, [22]{c=W16} had no tie found and [32]{c=W16} stayed unresolved. For [42]{c=W16c} domains no
page of the site could be read; those rest on Wikidata or stayed unresolved.

### The deal and lawsuit comparisons

Both comparisons ask whether the sites of one kind of owner are refused more often than comparable
news-like sites. Both leave Anthropic out: they concern deals with, and lawsuits against, *other* AI
developers. @tbl:compare sets out what counts.

| | Deals | Lawsuits |
|:----------------|:-------------------------------------|:-------------------------------------|
| What counts | A license or partnership in which a publisher's content goes to an AI developer, for training or for use in its products | A case by a content publisher against an AI developer over the use of its content |
| What does not | A publisher only buying or using AI tools; supplying structured data, such as financial data | Regulatory complaints; trademark-only cases |
| AI developers | All but Anthropic | All but Anthropic |
| Cut-off date | Announced by 2026-11-11, the day before the run | Filed by 2026-11-11 |
| Exposed sites | News-like sites covered by a deal | News-like sites of an owner that sued |
| Left out | Owners with an Anthropic deal | Owners that sued Anthropic, or sued another developer only after the cut-off |
| Compared with | News-like sites of other owners, including those with only a later deal or a structured-data deal | News-like sites of other owners |
| Similar means | Same rank band, region, lawsuit status and Common Crawl opt-out status by the same cut-off date | Same rank band, country and deal status |

Table: What the deal and lawsuit comparisons count. {#tbl:compare}

Anthropic's own deals and lawsuits allow no estimate; Section 4 says why.

**How sites are compared.** Sites are sorted into cells of similar sites. The expected count gives each
site with a deal or a lawsuit (an *exposed* site) the refusal rate of the comparison sites in its cell. A
site that shares an owner family with an exposed site is not used for comparison. A cell supports an
estimate by itself only if it holds comparison sites of at least [20]{c=M12} owners.

**How the results are read.** Each comparison reports a ratio *per site*, where large portfolios weigh
more, and one *per owner*, where every owner weighs the same. Intervals come from [2,000]{c=M12}
bootstrap resamples of whole owners, on both sides. The rule for reading them was set in the plans:
"associated" needs both intervals to exclude [1]{.lit} on the same side and at least [10]{c=M12} exposed
owners in usable cells. Anything else is reported as counts, with no association claimed.

**Details for deals** (`study/deal-comparison/plan.md`). The deals come from trackers, company newsrooms
and the trade press, and the sites each covers from the owner's own pages (`study/deal-frame/`). An owner
is a group of domains linked by the deal and lawsuit records, a shared Wikidata parent or a shared brand
name. Such a group can join unrelated companies, but dropping the brand links does not change the reading
(`study/deal-comparison/findings.md`).

The rank bands merge the top two. The regions are the United States; Canada, the United Kingdom and the
EU; other; and a generic TLD with no known headquarters. A cell with too few comparison owners borrows
the rate of a wider region, but never across rank band, lawsuit or opt-out status; if that is not enough,
its sites are left out. A companion estimate uses rank band and region only. The per-owner figure is the
average refused share of the owners divided by their average expected share. The check that removes the
owners that contribute most was part of the plan. The cells do not hold owner size; a check by owner size
was added after an outside review of this paper (`study/deal-comparison/by_owner_size.py`).

**Details for lawsuits** (`study/dispute-comparison/plan.md`). The cases come from case trackers, court
records and news searches, in English-language sources. Cases can be missing, so an owner without a
lawsuit here is one with none recorded. A litigant owner is the parent company recorded with the case. A
comparison owner is a Wikidata family or, without one, a group of domains that share a brand name; any
other domain counts as its own owner.

The countries are the United States, Canada, the United Kingdom and other. Deal status comes from an
earlier and smaller ledger than the deal comparison's. Sites in cells with too few comparison owners are
left out. The per-owner figure is the average of each owner's own ratio. It is a different estimator from
the one used for deals, so the two per-owner figures should not be compared.

**What the plans did and did not fix.** Both plans were committed before the comparison was computed, but
neither was blind: overall refusal rates and a first result for deal holders were already known. For
deals, the code was also committed, tried on shuffled answers and amended once before its single run on
the real ones. For lawsuits, the plan came before the list of cases. It was amended once before the
comparison, but the code was committed together with the results, and three departures from the plan were
corrected after the results had been seen. The reading did not change. Both plans leave out the reference
sample. The figures in Section 4 include it, which departs from the plans; the planned runs read the
same.

**How independent the records are.** The first build of the deal records used a web tool that checks the
blocklist before it fetches a page, so which pages it could read could depend on the answers. Portfolios
left incomplete were then mapped again with a tool that does not check the blocklist
(`study/deal-frame/frame-notes.md`). While the lawsuits were being collected, a web tool that may check
the blocklist refused some publishers' pages. Neither collection can be called fully independent of the
answers.

### Robots.txt and category samples from sibling projects

**robots.txt.** Section 3 compares the blocklist with robots.txt in the top [3,000]{c=H04}, where
agent-view-study [@turczynski2026agentview] read the [1,548]{c=M16} robots.txt files it could get with
Python's standard parser. A site counts as disallowing a bot if its file bars that bot from a sample
article path.

**Servers that refuse bots.** news-ai-access-study [@turczynski2026newsaccess] requested the homepages of
news sites with a bot that identified itself, unless robots.txt disallowed the homepage to it. Section 3
uses the share of sites that turned it away or challenged it. The bot was not Anthropic's, so a refusal
shows that a site restricts bots, not that it restricts AI.

**Category samples.** The random samples by category are agent-view-study's, drawn on 2026-10-31:
gambling and adult domains from the lists of the StevenBlack hosts project [@black2026hosts], and live
phishing hostnames from the OpenPhish feed [@openphish2026feeds].

### Labels from a language model

Claude Haiku [5.5]{.lit} was asked for the site type and news status of all [100,000]{c=M17} domains from
the domain name alone, without seeing a page or an answer (`study/haiku-prompt-v1.md`). For [167]{c=M17}
domains it gave no valid answer, and they have no label. More than half of the domains were labeled
`unknown`: [52,341]{c=M17} for site type and [52,742]{c=M17} for whether the site is a news publisher.
The labels have not been validated. The one check is a repeat run on [200]{c=M15} domains, which gave the
same news-publisher label for [94.5%]{c=M15}; that measures consistency, not accuracy. The model also
comes from the company whose blocklist is under study. No headline result uses these labels. They serve
as an alternative definition of news in one sensitivity check of each of the deal and lawsuit comparisons
(Appendix C). The same model translated homepages for the human labeling, and gave no labels there.

### What was fixed in advance

@tbl:status gives the status of each analysis. "Not pre-set" means that there is no plan from before the
results.

| Analysis | Status | What was fixed, and when |
|:----------------------|:---------------|:------------------------------------------|
| Sibling projects' results: behavior tests, subdomain-only listings and stored copies (Section 1, Appendix A); best-known domains and omissions, category samples, robots.txt and servers that refuse bots (Section 3, Appendix B) | Descriptive | Taken from the sibling projects as they stand, except the count of Claude Code fetches without the check, pooled here from three tests after their results were known |
| Snapshot compared with other runs (Section 1) | Descriptive | The matching rule, before the comparison |
| News share, popularity, universities and government | Descriptive | Nothing in advance; a first look at the answers |
| Refusals by owner size, and refused sites with no recorded tie (Sections 2 and 4) | Post hoc | Nothing in advance; read from the overlap table of the deal comparison after its results were known |
| Owner families, and labels under several public suffixes (Sections 1 and 3, Appendix B) | Descriptive | The rule, before its first run; the Wikidata part was revised once after reading the families it made. The examples were picked from the results |
| Human reference sample | Estimate | Label definitions and the draw, before labeling. The intervals and the "news and media" grouping came after labeling; the grouping was written down before it was applied, but after first estimates with other groupings |
| Refusals by audience (Appendix B) | Estimate, indicative | The audience groups, before the code that applied them (2026-12-05, [15:54]{.lit}; code [15:56]{.lit} and [15:59]{.lit}), but after a first unweighted look at the refused sample domains had suggested the pattern |
| UT1 categories | Descriptive | Not pre-set |
| USTR reviews | Descriptive | Not pre-set; the split by review year is post hoc |
| Shadow libraries, lyrics sites and lawful book services (Section 3, Appendix C) | Descriptive | Not pre-set; the groups come from Wikidata types |
| Common Crawl opt-outs | Post hoc | Nothing in advance |
| Country reporting rule | Exploratory | The rule, before it was applied (2026-11-13, revised 2026-11-14), but after a first look had shown country figures |
| Pooled country model | Exploratory | The model, before it was fitted (2026-11-20, [18:57]{.lit} and [19:01]{.lit}; fitted [19:05]{.lit}), but after the same first look |
| News publishers by country, on news-ai-access-study's run (Appendix B) | Descriptive | Nothing in advance; a check made with the first look |
| EU domains, news-like and other | Exploratory | Not pre-set |
| Countries, the EU, categories and opt-outs by whole owners | Post hoc | Nothing in advance; added after an outside review of the paper |
| EU press-family test (Appendix B) | Exploratory | The test, before it was run (2026-12-03, [10:25]{.lit}; results [10:48]{.lit}); the question came from a result already seen |
| Owners of refused EU sites not marked news-like | Post hoc | Question raised by the EU result |
| Deals | Frozen plan, not blind | Plan (2026-12-05, [02:12]{.lit}), amendment ([02:37]{.lit}) and code ([03:00]{.lit}), before the single real run ([03:09]{.lit}); the figures here add the reference sample |
| Deals by owner size | Post hoc | Nothing in advance; added after an outside review of the paper |
| Lawsuits | Frozen plan, not blind | Plan (2026-12-04, [09:07]{.lit}) and amendment ([09:55]{.lit}), before the results ([10:02]{.lit}); corrected afterwards ([10:16]{.lit}); the figures here add the reference sample |
| Earlier deal ledger (Appendix C) | Post hoc | Nothing in advance |

Table: What was fixed before each result was seen. Dates and times (Central European) are those of commits in the study's private working repository, so readers cannot check them independently. The plans are published with their amendments marked; only internal references were removed. {#tbl:status}

### Software

The endpoint run and the country model used R [4.6.2]{.lit} [@rcoreteam2026r], with httr2 [1.3.0]{.lit}
for the requests and mgcv [1.9-4]{.lit} and jsonlite [2.0.0]{.lit} for the model. Most other analyses are
Python scripts that use only the standard library. Four R packages by the same author also played a part,
each at the development version cited. rurl [@turczynski2026rurl] reads the public suffix of each domain,
for a column of language hints that no result here uses. It relies on pslr [@turczynski2026pslr] for the
suffix list, and it depends on punycoder [@turczynski2026punycoder] for internationalized domain names
and on raddr [@turczynski2026raddr] for IP addresses.

## 1. The endpoint and how the blocklist behaves

**One snapshot, compared with three others.** Every result on the 100k comes from one run, asked on
2026-11-12/13. Three runs of the same endpoint stored by the sibling projects, asked between 2026-10-31
and 2026-11-25, share hostnames with it; each hostname was matched as sent. Of the [3,250]{c=A08}
hostnames shared with the run of 2026-10-31 [@turczynski2026agentview], [1]{c=A08} differs; its sample of
phishing hostnames is left out, because the source does not allow sharing them. Of the
[3,635]{c=A08} and [1,489]{c=A08} shared with the runs of 2026-11-10/11 and 2026-11-25
[@turczynski2026newsaccess], [none]{c=A08} differ. In these three comparisons, [159]{c=A08}, [795]{c=A08}
and [323]{c=A08} of the shared hostnames were refused in both runs. Across all [six]{c=A08} pairs of the
four runs, [2]{c=A08} answers differ, and both are the same hostname: refused on 2026-10-31 and allowed
later.

The 2026-10-31 run asked through claude.ai rather than the API, and the shared hostnames are the ones the
other projects asked: popular domains and news publishers. This compares answers on shared domains at
four dates. It does not show that the blocklist stayed the same between them, or why an answer changed.

**Domains marked refused also failed through the API.** `domain_info` answers without authentication on
claude.ai and on api.anthropic.com, with the same answers on the [four]{c=A01} domains compared. The
API's `web_fetch` follows it: the [five]{c=A01} domains it marked refused all failed with
`url_not_allowed` [@turczynski2026agentview]. A robots.txt refusal gives the same error, so this alone
does not show which check failed. The redirect tests below are better evidence: a listed target gives an
error of its own.

**The same blocklist on every surface tested.** On the [four]{c=A02} listed domains tested, every surface
agreed. So few hostnames cannot show whether a surface also blocks others of its own. The API returns
`url_not_allowed`; claude.ai and the desktop app return `SITE_BLOCKED`. claude.ai words a robots.txt
refusal differently, as `ROBOTS_DISALLOWED`, and a hostname refused by both comes back `SITE_BLOCKED`:
the blocklist is checked before robots.txt. On the API the two causes cannot be told apart
[@turczynski2026agentview].

**Entries cover hostnames and their subdomains, not brands.** Matching is case-insensitive and by suffix
on label boundaries. An entry covers its hostname and every subdomain of it, but not a longer label, a
hostname that merely contains it, or the same brand under another TLD [@turczynski2026agentview]. In the
100k, `thepiratebay.org` is refused, while the same label under [3]{c=A03b} other TLDs, `thepiratebay.se`
among them, is allowed. `vogue.com` is refused and `vogue.pl` is allowed, though the label `vogue` is
refused under most of its public suffixes in the 100k ([12 of 15]{c=A03c}).

**Redirects into a listed hostname are refused.** An allowed hostname that redirects into a listed one is
refused at the redirect ([11 of 11]{c=A04} live API fetches), with the error `invalid_tool_input`. A
listed start hostname is refused before anything else ([8 of 8]{c=A04}). Redirects between allowed
hostnames are followed ([9 of 11]{c=A04} live controls). The other [2]{c=A04} failed with
`url_not_allowed`: one fits a robots.txt file too large for the API, which then refuses the whole
hostname, and one is unexplained [@turczynski2026agentview].

**Claude Code checks first.** Claude Code's WebFetch asks the same blocklist before it fetches from the
user's machine, and a redirect into a listed hostname is refused at the model's next call
([12 of 12]{c=A06}) [@turczynski2026agentview]. According to the documentation, a setting turns this
check off. In three tests, WebFetch refused [21]{c=A06c} hostnames with the check on and none of them
with it off, when [13]{c=A06c} returned a page [@turczynski2026agentview]. So in Claude Code the
blocklist applies only while the check is on, and a refusal does not mean that the site itself would have
turned the request away (Appendix A).

The blocklist is not the only reason a fetch fails. Nor does an opt-out always keep a site out of an
answer: stored copies can outlive it (Appendix A).

## 2. Who is refused, and where

### Who

**Refusals are mostly news and media.** News-like domains are [6,101]{c=W01} ([6%]{c=W01} of the top
100k), and [17.6%]{c=W01} of them are refused. They hold [1,076]{c=W01} of the [1,692]{c=W01} refusals
([64%]{c=W01}). Other domains are refused at [0.66%]{c=W01}. The news-like signal covers only domains
with Wikidata or Curlie data, and it takes in TV, radio, magazines and journals.

Against the human reference labels, news and media sites (news publishers, magazines and broadcasters)
make up an estimated [68%]{c=W01b} of refusals ([95%]{.lit} interval [59% to 78%]{c=W01b}). News
publishers alone make up [56%]{c=W01b} ([46% to 67%]{c=W01b}), and local papers are the largest part
([26%]{c=W01b}); magazines add [9%]{c=W01b} and TV and radio sites that are not news publishers
[3%]{c=W01b}. So news and media are the majority of refusals over the whole interval, but news publishers
alone only on the estimate. The interval covers the draw of the sample, not labeling errors, and the
three-part grouping was chosen after first estimates (@tbl:status). By the estimates, the mix of refused
sites differs by audience; the differences were not tested (Appendix B).

News publishers are refused at an estimated [14%]{c=W01b} ([2% to 30%]{c=W01b}) against [0.8%]{c=W01b}
([0.5% to 1.7%]{c=W01b}) of other domains. The sample measures the first rate loosely: it cannot tell how
many publishers the metadata misses among allowed domains.

**Popular sites are refused more often, news-like or not.** Refusal falls from [5.10%]{c=W02} in ranks
[1-1k]{c=W02} to [0.91%]{c=W02} in ranks [50k-100k]{c=W02}, about [5.6]{c=W02}-fold. The fall is about as
steep for news-like domains (about [3.9]{c=W02}-fold) as for the rest (about [4.6]{c=W02}-fold;
@fig:popularity). More of the popular domains are news-like, but that does not account for the whole
gradient.

**Among news-like sites, those of large owners are refused more often.** This count is post hoc. It takes
the news-like sites with no Common Crawl opt-out whose owner has no deal or lawsuit, all as recorded by
the cut-off date of Section 4's comparisons. Of those whose owner has one domain in the top 100k,
[7.9%]{c=W24} are refused. The share is [15.4%]{c=W24} for owners of two to nine domains and
[33.9%]{c=W24} for owners of ten or more, a group of only [56]{c=W24} sites held by [23]{c=W24} owners.
These are plain shares, not adjusted for popularity. Owners are grouped as in the deal comparison: some
groups share only a brand name, and an owner whose links were missed counts as several.

![Share of domains refused, by Tranco rank (left, log scale) and, among news-like sites, by the number of domains their owner has in the top 100k (right; under each group, its refused sites and all its sites). The right panel is post hoc and covers only sites with no Common Crawl opt-out whose owner has no recorded deal or lawsuit. Open points: fewer than [100]{.lit} sites.](figures/fig4-popularity.svg){#fig:popularity}

**Universities and government sites are almost never refused.** Universities, government agencies, `.gov`
and `.edu` have no refusal in any group ([457 to 1,074]{c=W03} domains each). Among government and
academic suffixes with at least [40]{c=W03} domains, one has a single refusal.

**Security: too few domains to tell. Gambling: no excess.** Among domains in the top 100k, no security
category shows an excess beyond chance, but the test is weak. In UT1's malware list [2 of 67]{c=W04} are
refused and in its phishing list [2 of 66]{c=W04} (observed over expected [2.04]{c=W04} and
[2.05]{c=W04}), with intervals including [1]{.lit}. The security lists reach the top 100k thinly, so this
says nothing about security sites elsewhere. Gambling domains are refused about as often as rank and news
status predict ([4 of 629]{c=W05}, ratio [0.73]{c=W05}).

**Circumvention, piracy and adult sites are above expectation but mostly allowed.** Circumvention sites
(UT1 redirector and VPN domains) and piracy sites (UT1 warez domains) are the clearest cases:
[8.5% to 9.7%]{c=W07} refused, about [10 to 11]{c=W07} times the expectation, yet about [91%]{c=W07} are
still allowed. Adult domains are refused [4.06]{c=W06} times as often as expected, but only [3.3%]{c=W06}
of them, and [97%]{c=W06} are allowed (@fig:categories). These excesses hold when whole owners are
resampled.

![UT1 categories: refused domains, and the ratio of observed refusals to those expected from rank band and news-like status, with [95%]{.lit} intervals. Only domains that UT1 lists themselves are counted, not those it reaches through a deeper hostname. Shown are the categories discussed here and UT1's press list; piracy is UT1's warez list. Appendix B names the others with an excess. Open points: the interval includes [1]{.lit}.](figures/fig3-categories.svg){#fig:categories}

<!-- include: tables/rates.md -->

### Where

**Countries above and below expectation.** These results are exploratory. Each country is measured
against the refusal rate expected from its mix of news-like sites and rank bands. Germany, France, the
United Kingdom and Poland are refused above it and China and Russia below it, under both a per-country
reporting rule and a pooled model that borrows strength across continents (@fig:countries). Poland's
interval includes [1]{.lit} under the Wikidata assignment. The United States cannot be told apart from
expectation. The three assignments stand for different things and cover different domains.

On news-like domains alone, the rule puts Germany, France, Spain and the United Kingdom above expectation
and Russia below it; the other countries it allows have no direction. The rule's size floors allow claims
on all domains for [11]{c=W11} countries and claims on news-like domains for [11]{c=W11}; Appendix B
counts the further countries with a direction under pooling only.

**The excesses of the United Kingdom and Poland rest largely on a few media groups.** Sites of one owner
are often refused together, so a few owners can carry a country's figure. The check by whole owners tests
for that. France and Germany stay above expectation under all three assignments, and China and Russia
stay below. The United Kingdom and Poland do not hold up as well.

*United Kingdom.* When whole owners are resampled, the interval excludes [1]{.lit} only by ccTLD
([2.59]{c=W09b}, [1.29 to 3.53]{c=W09b}), not by Wikidata ([1.43]{c=W09b}, [0.73 to 2.15]{c=W09b}) or
CrUX ([1.90]{c=W09b}, [0.37 to 3.11]{c=W09b}). Two newspaper chains hold [45 of the 84]{c=W09b} refused
domains by ccTLD, and without them the three ratios are [1.60]{c=W09b}, [0.88]{c=W09b} and
[0.59]{c=W09b}. On news-like domains alone, no assignment excludes [1]{.lit}.

*Poland.* Polish domains marked news-like are refused about as often as expected (ratios
[0.98 to 1.06]{c=W15b}), so the excess comes from domains without that mark. Many of the refused ones
still belong to media groups. The mark goes by what a site is, not by who owns it: the portal `onet.pl`
and the classifieds site `gratka.pl` do not carry it, yet both are refused and both are tied to the
publisher Ringier Axel Springer Polska. The mark is also incomplete. That publisher and two other media
groups, Eurozet and Agora, hold at least [18 of the 33]{c=W09c} refused domains by ccTLD, counting
domains with and without the mark. The domains left without the three groups show no excess (ratio
[1.00]{c=W09c}; [0.31]{c=W09c} by Wikidata, [1.05]{c=W09c} by CrUX), and with the groups resampled whole,
no assignment excludes [1]{.lit}. Allowed domains of the groups may be missing from the records, so these
figures show how much depends on the groups and are not corrected estimates.

![Pooled country refusal ratios (observed over expected for each country's news-like and rank-band mix) with [95%]{.lit} pointwise intervals, under three country assignments. Open points: the interval includes [1]{.lit}. The intervals treat domains of one owner as separate, so a solid point can still fail the check by whole owners.](figures/fig1-countries.svg){#fig:countries}

**The EU is above expectation, mostly through three countries.** This is exploratory and rests on
observed and expected counts alone, with no model. All news-like domains together stand at a ratio of
[1]{c=W15} by construction. EU news-like domains are above it under all three assignments: [398]{c=W15}
refused against [215.2]{c=W15} expected by ccTLD (ratio [1.85]{c=W15}), [380]{c=W15} against
[212.7]{c=W15} by Wikidata ([1.79]{c=W15}) and [128]{c=W15} against [92.6]{c=W15} by CrUX
([1.38]{c=W15}). Germany, France and Spain carry [92%]{c=W15b} of this excess by ccTLD, nearly all of it
by Wikidata and more than all of it by CrUX. The other member states together stand at [1.12]{c=W15b},
[1.00]{c=W15b} and [0.63]{c=W15b}.

News-like domains assigned to a country outside the EU fall below [1]{.lit} under all three assignments
([0.72]{c=W15}, [0.81]{c=W15}, [0.92]{c=W15}). Under CrUX the shortfall is small (@fig:eu), and with
whole owners resampled all three intervals reach [1]{.lit}. Domains without a country are in neither
group.

**EU domains not marked news-like are above expectation too.** By ccTLD there are
[8,296]{c=W14} such domains, with [150]{c=W14} refused against [51.2]{c=W14} expected. That ratio,
[2.93]{c=W14}, is higher than for news-like domains; it is [1.84]{c=W14} by Wikidata and [2.02]{c=W14} by
CrUX. France, Germany and Poland carry [53%]{c=W14} of the excess by ccTLD. With whole
owners resampled, the EU ratios of both kinds of domains stay above [1]{.lit} under all three assignments.

As in Poland, "not marked news-like" does not mean outside the media. Most of these refused domains,
[96]{c=W16} of [150]{c=W16}, are tied to a publishing or broadcasting group by their own pages or
Wikidata, in a coding made after this result was seen; for [22]{c=W16} no tie was found and [32]{c=W16}
stayed unresolved (Appendix B). Allowed domains were not coded, so this cannot say whether such ties
explain the excess.

![Observed over expected refusals for EU and non-EU domains, news-like and other, under three country assignments. Non-EU: assigned to a country outside the EU; domains without a country are left out. Log scale. Dotted line: the ratio for all news-like domains, and for all other domains, [1]{.lit} by construction. No intervals are shown, so solid points do not mark strong evidence here.](figures/fig2-eu.svg){#fig:eu}

## 3. How selective the blocklist is

None of the evidence here shows how entries are chosen. The blocklist covers some sites and not others
like them. That is consistent with curation by hand, but partial, outdated or popularity-based automated
feeds, or a mix, could look the same.

**The best-known adult sites, but not the same label under other TLDs.** In the top [3,000]{c=H01}, the
best-known adult domains are listed while the same labels under other TLDs are not
[@turczynski2026agentview]. The 100k shows the same pattern: `pornhub.com` is refused and `pornhub.org`
is allowed, although `www.pornhub.org` redirects to `www.pornhub.com` [@turczynski2026agentview];
`xvideos.com` is refused and `xvideos.es` is allowed. In each case the `.com` is the only refused domain
with that label in the 100k ([1 of 5]{c=H01b} and [1 of 11]{c=H01c}). A complete filter by category or by
content would be expected to catch all of them, if the sites are alike; their content and owners were not
compared.

**Well-known sites that are not listed.** agent-view-study also asked the endpoint about well-known sites
picked by hand, whether or not they are in the Tranco list [@turczynski2026agentview]. The blocklist
holds some gore, torrent and fringe sites, but others of the same kinds came back as allowed, among
them LiveLeak, Nyaa, Kiwi Farms and Gab, as did the state media outlets RT and Sputnik.

**No blanket block by category.** Random samples by category find [0 of 303]{c=H03} gambling,
[0 of 150]{c=H03} live phishing and [1 of 150]{c=H03} random adult domains listed
[@turczynski2026agentview]. In the 100k, most adult, circumvention and piracy sites are still allowed,
although Section 2 reports an excess for these categories. A feed that supplies only part of a category
is not ruled out.

**Associated with robots.txt, without simply reproducing it.** In the top [3,000]{c=H04}, [67.8%]{c=H04}
of listed sites with a readable robots.txt disallow at least one of Anthropic's bots, against
[19.1%]{c=H04} of sites not listed [@turczynski2026agentview]. These shares are not adjusted for news
status, which is associated with both. The overlap is incomplete in both directions: the remaining listed
sites disallow none of these bots for the path tested, and [252]{c=H04} sites disallow ClaudeBot and are
not listed.

Listed sites also disallow ClaudeBot more often than OpenAI's GPTBot, while sites not listed do not
(@fig:signs) [@turczynski2026agentview]. So being listed is tied more closely to rules against
Anthropic's bot than to rules against OpenAI's. No test was made of this difference.

**Associated with servers that refuse bots.** Among news domains on the blocklist whose servers gave a
clear response to a self-identified research bot, [30.05%]{c=H04c} turned it away or challenged it at the
homepage, against [11.58%]{c=H04c} of news domains not on it [@turczynski2026newsaccess].

**Associated with Common Crawl opt-outs.** Of the refused news-like domains in the top 100k,
[36.7%]{c=L05c} are in Common Crawl's opt-out ledger, against [5.2%]{c=L05c} of the allowed ones. This
count is post hoc; Section 4 looks at the ledger from the other side.

![Share of sites that show a sign of restricting AI or bot access, among sites on the blocklist (black) and not on it (gray). The three groups are different sets of sites, so compare shares within a pair of bars, not between groups. Sources: agent-view-study for robots.txt, this study's run and the opt-out ledger for Common Crawl, news-ai-access-study for the research bot. No share is adjusted for popularity, and those for robots.txt are not adjusted for news status either.](figures/fig5-signs.svg){#fig:signs}

**Often whole portfolios, but not always.** Sister domains, legacy domains and whole chains are often
refused together, but many families are split: of the [76]{c=H05} Wikidata families with a refusal,
[32]{c=H05} also have an allowed domain. Counting per family gives a refusal share of
[1.61% to 1.65%]{c=H05}, against [1.69%]{c=H05} per domain. That says little about chains, because only
[3,255]{c=H05} domains, [156]{c=H05} of them refused, are in a Wikidata family of two or more.

**USTR listings, shadow libraries and lyrics sites.** Section 4's USTR result is another selective
pattern: domains listed in a USTR review are mostly refused (a post hoc split by review year is in
Appendix C), while the shadow-library domains that no review lists are all allowed ([0 of 6]{c=H07b}
refused). Some of those are other addresses of services the reviews name. A service can be refused
without a USTR listing: no review lists a lyrics site, and [5 of 13]{c=H07b} are refused.

## 4. Legal and commercial ties

**Confounding.** Publishers with AI licensing deals, publishers that sued AI developers, publishers that
asked Common Crawl to remove their sites, and large news chains overlap, and all of them are mostly news.
None of the associations below is independent of the others or of news status.

**Many refused sites have none of these ties on record.** Of the [1,076]{c=L13} refused news-like sites
in @tbl:overlap, [466]{c=L13} ([43%]{c=L13}) have no Common Crawl opt-out of their own, and their owner
has no lawsuit, no deal with another AI developer of the kinds compared below and no Anthropic deal. This
count is post hoc. The records are incomplete, so some of these sites may have a tie that was missed.

**Anthropic's own deals are too few to read, and lawsuits against it cannot be separated from lawsuits
against others.** Of the [11]{c=L12} news-like sites whose owner has a deal with Anthropic, [4]{c=L12}
are refused. That cannot show whether such a deal makes a listing more or less likely. Most of
Anthropic's recorded deals supply financial or other structured data, not news. Every owner of news-like
sites that sued Anthropic also sued another AI developer, so no estimate was made for lawsuits.

**Deals with other AI developers: associated with refusal by the pre-set rule, among owners with no
recorded lawsuit.** The comparison was frozen, with its code, before the endpoint's answers were joined
to the deal records compiled for it. It gives a usable estimate only for sites of owners that have a
licensing or partnership deal with an AI developer other than Anthropic and no recorded lawsuit. They are
refused about twice as often as comparable news-like sites of the same rank band, region and Common Crawl
opt-out status: [144 of 303]{c=L09} sites against [63.2]{c=L09} expected. The ratio is [2.28]{c=L09}
([1.60 to 2.92]{c=L09}) per site, which weighs large portfolios more, and [1.81]{c=L09}
([1.36 to 2.32]{c=L09}) per owner, across [88]{c=L09} owners (@fig:ties).

![Observed over expected refusals for news-like sites whose owner has a deal with, or a lawsuit against, an AI developer other than Anthropic, with [95%]{.lit} intervals from resampling whole owners. Sites: the ratio per site. Owners: the ratio per owner, computed differently for deals and lawsuits, so the two should not be compared. Held equal: rank band, region and opt-out status (deals without a lawsuit); owner size and opt-out status (the two post hoc rows by owner size); rank band and region only (any deal, which mixes in lawsuits, opt-outs and owner size); rank band, country and deal status (lawsuits). Open points: the interval includes [1]{.lit}.](figures/fig6-ties.svg){#fig:ties}

*What this leaves out.* All [281]{c=L09} news-like sites of the [18]{c=L09} deal owners that also sued
([261]{c=L09} of them refused) are left out for want of comparable sites. Holding only rank band and
region, over all [584]{c=L09} news-like deal sites, the ratio is [5.36]{c=L09} per site and [2.95]{c=L09}
per owner ("any deal" in @fig:ties), but that contrast mixes deals with lawsuits, opt-outs and owner
size. @tbl:overlap shows how these overlap.

*How far it can be trusted.* The result rests on few owners: without the [seven]{c=L09} that contribute
most, an interval reaches [1]{.lit}. The plan left out the reference sample; these figures include it,
and the plan's own run without it reads the same. Part of the deal records was first built with a fetcher
that checks the same blocklist, so the records are not fully independent of the answers. This is an
association, not evidence of why the sites are listed.

**Deals by owner size: the excess holds for smaller owners and cannot be read for large ones.** The plan
did not hold owner size equal, and it matters: most of these deal sites belong to owners with ten or more
domains in the top 100k, and such owners are refused more often with or without a deal. A post hoc check
compares deal sites with sites of the same owner-size group (under ten domains, or ten and more) and
opt-out status.

*Fewer than ten domains.* Of these owners' deal sites, [35 of 94]{c=L10} are refused against
[13.7]{c=L10} expected (ratio [2.56]{c=L10}; @fig:ties). The excess stays when rank band is held equal
too ([1.85]{c=L10}, [1.21 to 2.63]{c=L10}) and region as well ([2.11]{c=L10b}, [1.45 to 3.00]{c=L10b}).
It also stays, with rank band held equal, when owners of one domain and owners of two to nine are kept
apart: [1.79]{c=L10b} ([1.15 to 2.68]{c=L10b}) per site and [1.75]{c=L10b} ([1.19 to 2.52]{c=L10b}) per
owner.

*Ten or more domains.* Here [109 of 209]{c=L10} deal sites are refused against [114.2]{c=L10} expected
(ratio [0.95]{c=L10}), and the interval is too wide to read. Only [24]{c=L10} large owners without a deal
are there to compare with, and the ratio moves between [0.95]{c=L10} and [1.52]{c=L10} depending on what
else is held equal. So for large owners these data cannot separate a deal from size.

<!-- include: tables/overlap.md -->

**Lawsuits against other AI developers: the pre-set rule is not met.** The rule, fixed before the cases
were collected, needed both the per-site and the per-owner interval to exclude [1]{.lit}. Of the
[155]{c=L03} litigant sites in usable cells, held by [31]{c=L03} owners, [100]{c=L03} are refused against
[58.4]{c=L03} expected; another [133]{c=L03} sites had too few comparison owners. Litigant sites are
refused more per site (ratio [1.71]{c=L03}) but not per owner ([0.98]{c=L03}), where the interval
includes [1]{.lit} (@fig:ties): a few large chains drive the per-site figure. No association is claimed,
but this is not evidence that there is none. As for deals, the figures include the reference sample the
plan left out, and the plan's own run reads the same. These records, too, were partly collected with a
web tool that may check the blocklist.

**Common Crawl opt-outs.** Of the domains in the Common Crawl opt-out ledger, [457 of 837]{c=L05} are
refused ([54.6%]{c=L05}), against [1.25%]{c=L05} of domains not in it. Among news-like domains the shares
are [60.3%]{c=L05} and [12.5%]{c=L05}, and among the rest [34.1%]{c=L05} and [0.59%]{c=L05}. Counting
only requests dated before the run, [457 of 834]{c=L05b} are refused against [131.2]{c=L05b} expected
from rank band and news-like status (ratio [3.48]{c=L05b}, [2.66 to 4.18]{c=L05b} with whole owners
resampled). This analysis is post hoc.

Requesters differ sharply: [199 of 253]{c=L06} domains filed by the News Media Alliance are refused, but
none of Nexstar's [66]{c=L06}, Warner Bros. Discovery's [32]{c=L06} or a Norwegian clearing service's
[29]{c=L06}. Many domains in the ledger are not refused, and many refused domains are not in the ledger.
That does not show whether such requests added entries to the blocklist.

**USTR Notorious Markets.** Of the USTR-listed domains in the 100k, [23 of the 31]{c=H07} are refused,
against about [0.9]{c=H07} expected from rank, across marketplaces, a hosting provider, cyberlockers and
stream rippers. USTR listings are allegations by right holders, not adjudicated findings. The 2021 and
2022 reviews were added after a first look at the answers for the later ones. The split by review year
was also chosen after that look and is in Appendix C.

## 5. Discussion

<!-- Claims behind each paragraph. What the list is: A02, A03, W01b, W02, W24. One sign among several: H04, H04b, H04c, L05. Researchers: A02, W01,
W02, W09. Site owners: A01, A02, A03, A04, A05, H04. Users: A02, H04. Open: L05, L08, L09, X01, X05. -->

So far as the evidence goes, Anthropic's blocklist [@anthropic2026datausage] is a set of hostnames, each
covering its subdomains, checked before robots.txt, with the same result on every surface tested. In the
top 100k its refusals are mostly news and media, and popular sites are refused more often. Among
news-like sites, so are those of large owners, in a post hoc count not adjusted for popularity.

**One sign among several.** Being on the blocklist is associated with other signs that a site restricts
AI access or bots: robots.txt rules against Anthropic's bots in the top [3,000]{c=H04}, requests to leave
Common Crawl, and, among news sites, servers that turn bots away. These signs overlap without matching.
This is consistent with a listing being one part of a site's wider effort to keep AI tools out. But news
status is associated with these signs too, and the data do not show that listed sites asked for it.
Blocking by IP address was not tested.

**For researchers.** Most measurement of AI access has looked at the publisher's side: what sites declare
and how they respond to AI clients. This blocklist sits on the other side. My interpretation is that it
can act as a hidden third variable. Refusal differs by site type, popularity and country, so groups of
sites that differ in these can also differ in how many Claude may fetch. A study of access, citation or
visibility that includes Claude and does not check the blocklist may be measuring the blocklist. Error
messages do not always settle it: on the API, a listed hostname and a robots.txt refusal look the same.

**For SEOs and site owners.** The blocklist is one more thing to audit. A listed site is refused whatever
its robots.txt says, unless the check is turned off in Claude Code. Being listed and disallowing
Anthropic's bots are associated, but neither implies the other. An entry covers a hostname and its
subdomains but not the same label under another TLD, so each domain of a brand has its own answer.
Redirects count too: an allowed hostname that redirects into a listed one is refused. `domain_info` gives
the answer for one hostname at a time. Send it the bare hostname: a full URL comes back as allowed even
when its hostname is listed (Appendix A). An allowed answer does not promise that a fetch will work,
because the blocklist is not the only reason a fetch fails.

**For users.** If Claude refuses a site, this blocklist may be why, on claude.ai, in the desktop app,
through the API or in Claude Code. A listed hostname is refused before any page is fetched, so the
refusal does not describe the page, and it does not by itself show that the site opted out. claude.ai
words the two cases differently: `SITE_BLOCKED` for the blocklist and `ROBOTS_DISALLOWED` for robots.txt.
A site refused by both shows `SITE_BLOCKED`. Claude Code fetches pages from the user's own machine, but
first sends the hostname to Anthropic for this check [@anthropic2026datausage].

**What stays open.** Refusal is associated with licensing deals with other AI developers and with Common
Crawl opt-outs, but these overlap with each other, with owner size and with news status, so neither can
be read as the reason a site is listed. This paper does not test other explanations. Publishers or their
associations may have asked Anthropic directly, for whole portfolios at once. Copyright and
press-publisher rules in the EU and the United Kingdom may have prompted such requests. And listings may
follow use: a list built from complaints or from what users ask for would hold fewer sites from countries
where Claude is little used or not offered. Exploratory comparisons of
countries by AI use and by where Claude is offered cannot settle this and are not reported here.

## 6. Limits

- **Snapshots.** Each run is one pass over its domains and shows the blocklist on its own dates (see the
  comparison in Section 1). No run dates when an entry was added or removed, and none describes the
  blocklist beyond the sites asked about.
- **Dates.** Several sources postdate the answers, among them UT1 (2026-12-03), USTR reviews (retrieved
  2026-12-03/04), the Common Crawl ledger (2026-12-02) and the Wikidata query for book services and
  lyrics sites (2026-12-04). The Wikidata owner families were read on 2026-11-13/14, as the run ended.
- **The news-like signal** covers domains with Wikidata or Curlie data ([36%]{c=X03}; [274]{c=X03}
  refused domains have no source). Against the human labels it is accurate among refused domains:
  [91%]{c=X03} of refused publishers are news-like, and [80%]{c=X03} of refused news-like domains are
  publishers. The sample cannot pin down how many publishers it misses among allowed domains, so every
  news-like refusal rate is the signal's, not the true publisher rate.
- **Reference labels.** The labeled-sample figures are estimates with wide intervals; the allowed side of
  the sample is thin. One person labeled it.
- **Linked domains.** Domains of one owner are often refused together. The category and country intervals
  treat them as separate and are probably too narrow. When whole owners are resampled, the directions of
  France, Germany, China, Russia, the EU and the site categories with an excess hold. The United
  Kingdom's then holds under one assignment for all domains and under none for news-like domains, and
  Poland's under none.
- **Owner records.** Owners with a deal or a lawsuit were mapped from their own pages, the others only
  through Wikidata and brand names. A large owner without a deal can therefore be counted as several
  small ones, which can make the intervals of those comparisons too narrow and blur the check by owner
  size. The check by whole owners in Section 2 uses the same links and can miss owners in the same way.
- **Popular sites only.** The frame is the Tranco top 100k; nothing here describes the long tail.
- **No mechanism.** The blocklist is Anthropic's [@anthropic2026datausage], but how its entries are
  chosen and why a site is on it are not public. Nothing here shows either.

## Appendix A. Endpoint details

- **Subdomain-only listings** are rare in another frame: in news-ai-access-study's run,
  [2 of 1,666]{c=F03} refused subdomains belonged to a domain that was itself allowed
  [@turczynski2026newsaccess].
- **Input quirks.** A URL or a hostname with a port comes back allowed even for a listed hostname, and
  malformed input comes back allowed [@turczynski2026agentview]. Anyone reusing the endpoint as a lookup
  must send bare hostnames.
- **Claude Code's documented preflight.** Only the hostname is sent; an allowed hostname is remembered
  for five minutes; the check runs whichever provider serves the model; a setting
  (`skipWebFetchPreflight`) turns it off [@anthropic2026datausage; @turczynski2026agentview]. Only the
  setting was tested here; the rest is documentation, not observation.
- **Claude Code without the preflight.** The [21]{c=A06c} hostnames that the check refused were fetched
  again with the setting on, most of them once, between 2026-11-28 and 2026-12-04
  [@turczynski2026agentview]. None was refused by the check: [13]{c=A06c} returned a page, [4]{c=A06c}
  redirected to another address, [3]{c=A06c} answered with HTTP status [402]{.lit} (payment required) and
  [1]{c=A06c} timed out. The hostnames were picked by hand or drawn by kind of failure, so these counts
  do not describe the blocklist as a whole. Whether Claude Code still sent the hostname to the endpoint
  was not observed.
- **Stored copies.** A site that is not listed but now disallows Claude's user agent was still served
  through the API from a copy dated months earlier [@turczynski2026agentview]. This is one case, and the
  copy's date does not show when the site opted out.

## Appendix B. Who and where: supporting results

- **Security.** Hostname-only security domains are refused below the rank expectation (ratio
  [0.08]{c=W04b}), but such a hostname is often only a customer of the platform whose domain was asked
  about; a pilot found [0 of 150]{c=W04b} live phishing hostnames listed [@turczynski2026agentview].
  Gambling pilot: [0 of 303]{c=W05b} domains listed [@turczynski2026agentview].
- **UT1 press.** UT1's own press category: [248 of 534]{c=W08} domains refused ([46.4%]{c=W08}),
  [2.65]{c=W08} times the expectation ([1.53 to 3.72]{c=W08} with whole owners resampled). One newspaper
  chain holds [93]{c=W08} of these refusals; without the two largest owners the ratio is [1.71]{c=W08}.
- **Other UT1 categories.** Among categories with at least [10]{c=W08b} domains, these also have an
  interval above [1]{.lit}: audio-video, celebrity, sports and a library list, which hold many news-like
  domains, and, on only [3 or 4]{c=W08b} refusals each, chat, file hosting and financial.
- **Refusals by audience.** On the estimates, refusals of sites aimed at a US audience and of sites aimed
  at an EU audience are both mostly news and media ([82%]{c=W01c}, [45% to 97%]{c=W01c}, and
  [76%]{c=W01c}, [51% to 92%]{c=W01c}). Local newspapers are about half of US refusals against a quarter
  of EU ones, and magazines and broadcasters are [23%]{c=W01c} of EU refusals against [8%]{c=W01c} of US
  ones. Refusals of sites aimed at a broad international audience are mostly other sites (an estimated
  [92%]{c=W01c}, [40% to 99%]{c=W01c}). These describe what refusals are made of, not how often each
  audience is refused. They rest on [37]{c=W01c} US, [67]{c=W01c} EU and [19]{c=W01c} broad refused
  domains in the sample. The differences were not tested directly and are indicative only.
- **Further countries.** Another [22]{c=W10} countries have a direction under pooling only, across at
  least two assignments ([7]{c=W10} above, [15]{c=W10} below). The model pulls small countries toward
  their continent and its intervals are not adjusted for their number, so these are weak.
- **The reporting rule's floors.** A country's row under an assignment is claim-eligible for all domains
  at [600]{c=W11b} domains or more, and for news-like domains at [60]{c=W11b} or more. A country can
  carry a claim only when it is claim-eligible under at least two assignments, so one eligible cell is
  not enough. @tbl:countries lists the countries with a claim-eligible row under at least one assignment,
  and the near misses: rows within [10%]{.lit} below a floor.

<!-- include: tables/countries.md -->

- **News publishers, independently.** news-ai-access-study's run on news-publisher domains
  [@turczynski2026newsaccess] points broadly the same way, without adjustment for popularity. Of
  [21,870]{c=W13} domains with one country, [4.50%]{c=W13} are refused. By country the shares are France
  [58.7%]{c=W13}, Germany [31.0%]{c=W13}, the United Kingdom [26.4%]{c=W13}, Spain [22.0%]{c=W13}, Poland
  [12.5%]{c=W13}, Canada [10.8%]{c=W13}, the United States [4.1%]{c=W13}, and China and Russia
  [0]{c=W13}.
- **Refused EU domains not marked news-like, by owner.** Of these [150]{c=W16} domains, [96]{c=W16} are
  tied to a publishing or broadcasting group, [89]{c=W16b} of them in the marks of all three models; for
  [22]{c=W16} no tie was found, which does not mean that there is none, and [32]{c=W16} stayed unresolved
  (an unplanned coding; the ownership share was not assessed). The tied domains include classifieds, job
  boards, portals, magazine brands, broadcasters' sites and the groups' own corporate sites. A pre-stated
  test that removed domains sharing a family with a news title did not explain the excess. Its family
  links are narrower than the ties coded here and cover few of the tied domains, so it says little either
  way.
- **Web spam** is not testable: no time-matched, independent label with usable coverage exists.
- **Brand families.** One label is refused under [23 of its 24]{c=H06} public suffixes, while several
  magazine and news brands are refused in some countries' editions and not in others. These families
  share a label; whether the editions share an owner was not checked.
- **Site-type labels** from Claude Haiku are unvalidated and come from the model family whose endpoint is
  under study; no headline result uses them.

## Appendix C. Legal and commercial ties: supporting results

- **USTR by review year** (post hoc): domains nominated in a 2023 to 2025 review, [19 of 20]{c=H07b}
  refused ([76% to 99%]{c=H07b}); domains nominated only in 2021 or 2022, [0 of 4]{c=H07b}; domains
  listed only as a related site or a market's own site, [4 of 7]{c=H07b}. These make up the [31]{c=H07}
  of Section 4. For comparison: shadow-library domains that no review lists, [0 of 6]{c=H07b}; lyrics
  sites, none of them in a review, [5 of 13]{c=H07b}; lawful book services, [3 of 857]{c=H07b}.
- **The deal ledger** (post hoc, a ledger not a census): publishers with AI licensing deals with firms
  other than Anthropic, [113 of 165]{c=L01} domains refused against [44.8]{c=L01} expected (ratio
  [2.52]{c=L01}); one partner [2.12]{c=L02}, two or more [2.84]{c=L02}. Superseded by the frozen
  comparison in Section 4.
- **The deal comparison with the model's labels** as the definition of news reads the same: [2.18]{c=L11}
  ([1.39 to 3.04]{c=L11}) per site and [1.81]{c=L11} ([1.34 to 2.35]{c=L11}) per owner.
- **The lawsuit comparison's sensitivities**, the one with the model's labels included, all give the same
  reading. Without owners that have a deal in the earlier ledger, [20 of 62]{c=L03b} litigant sites in
  usable cells are refused (ratio per site [2.71]{c=L03b}, [0.00 to 4.42]{c=L03b}).

## Data and code availability

The code, the data and the source of this paper are in a public repository,
<https://gitlab.com/bart-turczynski/claude-api-domain-info-study>, mirrored on GitHub. The version used here is
archived on Zenodo:
[[https://doi.org/10.5281/zenodo.24904749]{.lit}](https://doi.org/10.5281/zenodo.24904749). The evidence
cited from sibling projects is archived separately, as
[agent-view-study](https://doi.org/10.5281/zenodo.24904751) and
[news-ai-access-study](https://doi.org/10.5281/zenodo.24904755).

**What can be reproduced.** The archive and the repository together give the same numbers, tables and
figures, and one command builds the paper from them. Asking the endpoint again is a different
exercise: a new run is a new snapshot of the blocklist, and its answers may differ.

**Licenses.** The code is under the MIT license. The paper and the study's data are under CC BY
[4.0]{.lit}, except tables adapted from share-alike sources, which keep their source's license.
Third-party inputs stay under their own terms, listed in `DATA-SOURCES.md`.

## Ethics and measurement

**The endpoint.** `domain_info` is public and answers without a login. The run sent one request at a
time, with a random pause between requests and a user agent that named the study and carried a link to my
site. It was set to wait when the server asked it to, to pause after repeated rate-limit answers or
failures, and to give up after several such pauses in a row. The settings are in `config/domaininfo.dcf`.
The requests carried domain names only, and I collected no data about users.

**Other sites.** For the human reference labels I fetched and took screenshots of the public homepages of
the sampled domains. The fetches used a desktop browser's user agent and the screenshots a headless
browser; neither named the study, and the script did not check robots.txt. Public pages of publishers and
AI companies were also read, with AI assistants, to compile the deal and lawsuit records.

For the owners of the [150]{c=W16} refused EU sites not marked news-like, a script asked each site for its
homepage and for a few pages that say who runs it (imprint, about, terms, privacy, contact), and
Wikidata for the matching items. It used the settings of the endpoint run: one request at a time, a
random pause between requests and the user agent that named the study. It read each site's robots.txt
first, asked for no page that the file disallowed for the study, and asked for none when the file could
not be reached. It did not follow redirects to other domains. The saved copies are not published; the
repository lists their addresses, dates and hashes (`study/country-explain/eu-owner-pages.csv`).

## Use of AI tools

All work was done with AI tools, mostly Claude, some with ChatGPT via Codex and Gemini [4]{.lit} Neon via
Antigravity; the research and the paper would not exist without them. Claude is made by Anthropic, whose
blocklist this paper studies. Model versions are given below where the repository records them.

- **Code and analysis.** The code and analysis scripts were written with AI assistants and reviewed and
  tested by me. The working repository's commit history names Claude Opus [5.5]{.lit} for most of this work and Claude Sonnet
  [5.5]{.lit} and Claude Haiku [5.5]{.lit} for a few commits; some commits name no model.
- **Design review.** Codex reviewed the plans of the lawsuit and deal comparisons before they were frozen
  (`study/dispute-comparison/plan.md`, `study/deal-comparison/plan.md`). Gemini [4]{.lit} Carbon, via
  Antigravity, also reviewed the deal plan. The approach of the test of EU domains not marked news-like
  was discussed with Codex before it was run (`study/country-explain/prereg-eu-2026-12-03.md`).
- **Review of the paper.** Codex (GPT-[6.1]{.lit}-Sol) and Gemini [4]{.lit} Neon reviewed a full draft
  for claims stronger than their evidence, and Google's Deep Review then read the corrected draft. Claude
  checked their findings against the evidence and recommended what to do with each, I approved that, and
  Claude made the changes.
- **Prose.** The text was drafted with AI and edited by me.
- **Site labels from a model.** Claude Haiku [5.5]{.lit} was asked for the site type, news status and
  language of every domain in the Tranco top 100k, from the domain name alone
  (`study/haiku-prompt-v1.md`), after a pilot with an earlier prompt, which is not published. These labels are
  unvalidated. The one check, a repeat run on a small sample, measures consistency and not accuracy
  (`study/limits.md`). No headline result uses them; they feed sensitivity variants of the deal and
  lawsuit comparisons.
- **Deal and lawsuit records.** These were compiled with AI assistants from public sources, with the
  searches logged; the deal log leaves out failed page reads. A second pass rechecked a random tenth of
  the deals, more than half of them against the first source only (`study/deal-frame/frame-notes.md`).
- **Ownership of refused EU domains not marked news-like.** Three models (Claude Opus [5.5]{.lit},
  GPT-[6.1]{.lit}-Sol via Codex and Gemini [4]{.lit} Neon via Antigravity) each marked every domain for
  any tie to a publishing or broadcasting group, as described in Data and methods. The Claude agent had
  also prepared the extracts they read. Gemini's first run, whose prompt had been cut off, was discarded
  and repeated. I settled the domains on which the three did not agree, on rulings proposed by Claude.
- **Human reference labels.** I assigned these by hand, except the broadcaster mark, which follows a
  fixed rule. The labeling page showed no model label and no endpoint answer. It did show English
  translations of non-English homepages, made by Claude Haiku [5.5]{.lit}, beside the original text
  (`study/reference/README.md`).

I am responsible for every claim in this paper.

## Competing interests and funding

I am a marketer working on AI and search visibility, which is the origin of my interest in what AI tools
will and will not fetch. The study received no funding. Claude was provided at no cost by Anthropic
through the Claude for Open Source Program (six months of Claude Ultra, July 2026 to January 2027),
during which this research was done; Anthropic had no role in the study's design, analysis or writing and
did not see the paper or data before publication. The API use behind the site labels and the translations
was covered by credit included in that plan, no more than [$50]{.lit} in total. Codex (OpenAI) and
Antigravity (Google) were used under paid subscriptions. I have no other relationship with Anthropic,
OpenAI or Google.
