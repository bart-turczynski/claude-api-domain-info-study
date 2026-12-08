# Publisher–AI deal frame: search protocol

Written 2026-12-05, committed before any frame file. The frame lists publisher–AI deals and the
domains each deal covers. It is built blind to the `domain_info` blocklist: no answer from it is
read, fetched or searched for while the frame is built, and nothing about refusals is computed
here. A later frozen comparison (a separate unit) uses the frame.

## 1. What counts as a deal

**In scope.** A licensing deal, content partnership or data agreement between a *publisher party*
and an *AI company*, announced on or before **2026-12-05**.

- *Publisher party*: a news publisher, magazine or digital media group, news agency, broadcaster
  with a news or content site, book, academic or reference publisher, user-generated content
  platform that licenses its content (e.g. Reddit, Stack Overflow), stock-media library, or
  financial-data publisher whose content is licensed into an AI product.
- *AI company*: a firm that develops or runs a generative-AI model, assistant or AI answer
  engine (OpenAI, Anthropic, Google, Microsoft, Meta, Amazon, Apple, Perplexity, Mistral, ProRata,
  and others found), including its AI-content marketplaces (e.g. Microsoft's Publisher Content
  Marketplace) and revenue-share programmes (e.g. Perplexity's Publisher Program, ProRata's Gist).
- *Kinds* (`kind` column):
  - `license`: content licensed for training, grounding or display in AI answers, paid or with
    other consideration.
  - `partnership`: a content partnership without a stated licence: revenue-share programme
    membership, product integration of the publisher's content, joint AI product, or technology
    partnership that includes access to the publisher's content.
  - `data`: a data agreement where structured data (financial, scientific, reference) is
    supplied to an AI product, e.g. via an MCP connector or API.

**Out of scope.**
- Lawsuits, legal threats and disputes, against Anthropic or anyone else (another frame covers
  them). The seed's `kind=lawsuit` rows are excluded by this rule and listed in `frame-notes.md`.
- Pure technology or cloud deals where no publisher content flows to the AI company (e.g. a
  publisher buying ChatGPT Enterprise seats, or using a model to build its own tools), unless the
  announcement also grants the AI company content access.
- Deals with AI-licensing intermediaries that are not AI companies themselves (e.g. a publisher
  joining a licensing collective or Cloudflare pay-per-crawl) unless a named AI company is party.
- robots.txt decisions.
- Rumoured deals reported only as "in talks".

**What counts as one deal.** One row per (publisher party, AI company, announced agreement).
- A programme that many publishers join at once (e.g. Perplexity Publisher Program launch) gives
  one row per publisher party named in the announcement.
- A later expansion or renewal is a separate row only when announced as a new agreement (new
  product, new terms or a new content scope); otherwise it is noted on the original row.
- If one announcement names several AI companies (rare), one row per AI company.
- A deal whose publisher party is a subsidiary of a group is recorded under the party named in
  the announcement; the group appears in `scope_note`.

**Announcement date.** The date of the first public announcement (press release, newsroom post or
first trade-press report), as `YYYY-MM-DD`; `YYYY-MM` when only the month is known.

## 2. Sources and order of search

1. **Deal trackers**: Press Gazette's "Who's suing AI and who's signing" tracker; Digiday's
   AI-deal timeline and scorecard pieces; Columbia Tow Center / CJR ("Platforms and Publishers",
   AI deals tracker); Wikipedia lists of AI licensing deals, if any exist.
2. **AI companies' own newsrooms**: OpenAI, Anthropic, Google (Keyword blog), Microsoft, Meta,
   Amazon, Apple, Perplexity, Mistral, ProRata and others found in step 1.
3. **Publishers' own press releases and newsrooms**, for each deal found.
4. **Trade press**: Press Gazette, Digiday, Axios Media Trends, Nieman Lab, Adweek, The Verge,
   Reuters, Mediapost, and, in other languages, the main European trade press (see 3).

Each search or page read is logged in `searches.csv` (search_id, date_utc, source,
query_or_page, yield).

## 3. Languages

English, plus German, French, Spanish, Italian, Polish, Dutch and the Nordic languages (Danish,
Norwegian, Swedish, Finnish) where trade press covers deals (e.g. kress, Meedia, turi2, Horizont;
CB News, La Lettre, Les Echos; Prensa, El País; Prima Comunicazione; Wirtualne Media, Press.pl;
Villamedia, Adformatie; Journalisten, Medier24, Resumé). Languages not searched are stated in
`frame-notes.md`.

## 4. Verification of each deal

- A deal row is `verified=yes` when a first-party announcement (AI company or publisher) or a
  named trade-press or wire report confirms the parties and the date to the month.
- `partial` when the source confirms the parties but not the date, the kind, or the exact party.
- `no` when no source could be found; the row is kept and marked, never dropped silently.
- `source_kind`: `first_party_ai`, `first_party_publisher`, `trade_press`, `tracker`, `wire`.

## 5. Seed

The 136 rows of the existing ledger at commit `d5e4a51`
(`study/country-explain/research/deals.csv`) are the seed. Every in-scope seed row is re-verified
against a source and carries `seed_row=yes`. Seed rows that are lawsuits are out of scope and are
listed, not carried. Seed rows that could not be verified are kept with `verified=no`. The seed's
`main_domains` are not evidence; domains are re-sourced as in 6.

## 6. Domains each deal covers (`sites.csv`)

- Domains come from **first-party portfolio pages**: the group's own "our brands" page, annual
  report, about page, site footer, or the deal announcement itself when it names titles. Each
  domain carries its own `evidence_url`.
- **Group-level deals**: when the deal is announced for a group with no restriction, it covers
  every content title on the group's first-party portfolio page as of the frame date. When the
  announcement names specific titles, only those titles (and the group note says so).
- **What is a domain**: the registrable root (eTLD+1, e.g. `example.co.uk`), lower case, of a
  content-serving site. Corporate, investor-relations and careers sites are left out unless the
  content itself is published there. Licensee-run international editions are left out.
- **Large portfolios**: all content titles the portfolio page lists are recorded. If a group lists
  more than ~100 sites and the list cannot be read whole, its national and flagship titles are
  recorded and the truncation is stated in `frame-notes.md`.
- `owner`: the group that owns the domain at the frame date. `selection_reason`: why the domain is
  included (e.g. "listed on group brands page", "named in announcement").

## 7. Quality check

A random 10% of deal rows (Python `random.Random(seed).sample`, seed recorded in `frame-notes.md`)
is re-checked against a second source, or the first source is re-read where no second exists.
Sites for those deals are re-checked against their evidence URLs. Results go to
`second-pass.csv` (deal_id, checked_by_source, agrees, note).

## 8. Blindness

No file holding `domain_info` answers is opened; no `domain_info` call is made; no web search for
which sites Claude or Anthropic blocks. A page that turns out to report such blocks is closed at
once; the search log records that it was skipped, without what it said.

## 9. Boundary and freeze

If the frame outgrows one session, it stops at a coherent boundary (e.g. all deals of the top AI
companies), stated in `frame-notes.md`. `frame-freeze.json`, written last, holds the sha256 of
protocol.md, deals.csv, sites.csv, searches.csv and frame-notes.md.
