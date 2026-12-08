# Web spam and refusals: source assessment

The poster asks whether countries with a higher share of spam sites show fewer `domain_info` refusals. The plan had two stages. First, find independent spam labels or scores that match the frozen list in time and can be joined to it. Second, and only if a source gave defensible coverage, commit a comparison plan and then run it.

**Outcome: the hypothesis cannot be tested with the labels available.** No source passed stage 1, so stage 2 was not planned or run. No refusal figure (`can_fetch`) was read for any spam-labelled name. The one usable list labels 20 of the 100,000 names as whole domains, and only 7 of those as low-effort or spam content. That is under one expected refusal at the list's 1.69% rate, and no country can have a spam share.

## Target

- The list is Tranco `PY2NJ` (`inputs/tranco/README.md`): created 2026-11-11, covering the 30 days from 2026-10-13 to 2026-11-11, top 100,000 pay-level domains. The `domain_info` run took place on 2026-11-12 and 2026-11-13.
- **Time-matched** means the label describes a name's state within or next to that window. A source that only answers for today (December 2026) does not qualify, and nor does one last updated years earlier.
- **Independent** means the label is not produced by this study's own methods. That rules out the Haiku `parked_spam` label (10 names, from the name alone) and the human reference labels. The reference labels are also still in progress: none of the 101 labelled so far is `parked_spam`.
- **Joinable** means it can be matched with the URL-to-name rule in `external-sources.md`. Only a `root` match, meaning the whole registrable name, counts as a label for that name. `path` and `subdomain` matches are counted separately, and unmatched entries are kept.

## Sources assessed (checked 2026-12-02)

| Source | What it calls spam | Access and terms | Time match | Verdict |
| --- | --- | --- | --- | --- |
| BadWebsiteBlocklist (popcar2, GitHub) | Sites to remove from search results, in three sections: "Low Effort Articles (AI spam, copy-pasting…)", "Misleading Ad Websites", "Viruses, Tampered Downloads, Fake Versions of Real Websites". One maintainer reviews issues; each entry has an issue giving the reason. | Public download, CC0 1.0 | Git history. The last change before the window ends is commit `8c1cee43` (2026-10-10), and nothing changed until 2026-11-14 | **Assessed and downloaded.** Coverage too thin (below) |
| Spamhaus DBL | "Spam domain" (127.0.1.2) and "abused legit spam" (127.0.1.102) among other codes. These are domains seen in spam e-mail or with a poor reputation by heuristics. | DNS queries. Free only for low-volume non-commercial use through a free Data Query Service account. Public resolvers are refused. | Live state only. Listings expire and no dated archive is public | Excluded: needs an account, is not time-matched, and 100k lookups is not low volume |
| SURBL | "AB: abuse and spam sites", meaning domains found in spam messages | Free Query Service under volume limits. The data feed and rsync are paid. | Live state only | Excluded: not time-matched. The bulk feed is paid. Not queried |
| StopForumSpam toxic domains | Domains used by forum spammers (e-mail and link domains) | The downloads page refuses automated fetches (HTTP 403), and no licence text was found | Current file only | Excluded: terms unclear. Not downloaded |
| Super-SEO-Spam-Suppressor (NotaInutilis) | A mix of content farms, scrapers, copycats, generative-AI sites, scams, ads and malware, merged from more than 20 imported lists | WTFPL for its own entries. Imports carry their own licences, some none and one CC BY-NC-SA. The README tells LLM agents and generative-AI tools to stop using the repository | Git history | Excluded: the author refuses this kind of use, and the sources and licences are mixed. Only the README was read (its local copy was deleted). The list was not downloaded |
| SpamdexingSites (elliotwutingfeng) | "Spamdexing", search-index manipulation. The upstream source is not stated | BSD-3-Clause | The last list update was 2024-09-14 | Excluded: not time-matched |
| uBlock-Origin-dev-filter (quenhus) | Copycats of StackOverflow and GitHub | Unlicense | Last push 2025-04-24 | Excluded: stale and narrow |
| jwSpamSpy (joewein.de) | Domains in spam e-mail | Research and non-commercial use | Discontinued 2022-08-13 | Excluded |
| UT1 blacklists (Toulouse; `olbat/ut1-blacklists` mirror) | No spam category. Its categories include `fakenews`, `marketingware`, `redirector` and `publicite` | CC BY-SA 4.0 | Git history | Excluded: no spam label |
| Block List Project | No spam list. It has `scam`, `fraud`, `abuse`, `phishing` and `malware` | Unlicense | Git history | Excluded: no spam label |
| Cloudflare Gateway and Radar categories | Includes a "Spam" security category | Gateway needs an account, and categories appear only in its DNS logs. Radar needs an API token | Live state only | Excluded: needs an account or a key |
| Google Safe Browsing / Web Risk | No spam category (malware, social engineering, unwanted software) | API key | Live state only | Excluded |
| Moz Spam Score, Ahrefs, Semrush, DomainTools | Proprietary spam or toxicity scores | Paid, with an API key | Live state only | Excluded |
| WEBSPAM-UK2006/2007, Webb Spam Corpus 2011, ClueWeb09/12 spam rankings | Host-level web spam judged by people or by automated labels | Research use | 2006 to 2012 | Excluded: not time-matched |
| OpenWebIndex domain trust list (already stored, `openwebindex-a362477b`) | None: it is a positive trust list. Its URLhaus malware input is withheld | Open, with attribution | 2026-10-24 | Excluded: no spam field |

## BadWebsiteBlocklist coverage

Raw files are in `data/raw/badwebsiteblocklist-20261010/` (`uBlacklist.txt`, `LICENSE` and `fetch.json` with the commit and URLs; hashes in `data/raw/badwebsiteblocklist-20261010.sha256`). `python3 -I scripts/web_spam.py coverage` checks the list against the manifest and matches every rule. It writes `web-spam-matches.csv`, one row per rule with unmatched rules kept as `none`, and `web-spam-coverage.csv`, distinct names by section, best kind and rank band. Because the list is CC0, per-name matches are committed. Tests are in `tests/py/test_web_spam.py`.

The list has 418 rules: 171 low-effort, 214 misleading-ad and 33 virus/fake. 280 rules reach no Tranco name, and 138 reach 88 distinct names:

| Section | `root` names | `path` names | `subdomain` names |
| --- | ---: | ---: | ---: |
| Low Effort Articles | 7 | 6 | 2 |
| Misleading Ad Websites | 8 | 56 | 3 |
| Viruses, Tampered Downloads, Fake Versions | 5 | 0 | 1 |
| All sections (best kind per name) | 20 | 62 | 6 |

The 7 low-effort `root` names are `msn.com` (rank 96), `linux.com`, `geeky-gadgets.com`, `cybersecuritynews.com`, `eathealthy365.com`, `robots.net` and `blockchain.news`. Most of the misleading-ad matches are vendor blogs on a `path` (`/blog/*` on `kaspersky.com`, `nordvpn.com`, `semrush.com` and others). Under `external-sources.md`, a section of a site is not a label for the whole name.

**Hand audit.** All 20 `root` rows and all 8 `subdomain` rule rows were read against the rule text. Every `root` rule is a whole-host rule (`*://*.<name>/*`) whose host equals the Tranco name. Every `subdomain` host ends in the name it was credited to. `nutri.it.com` is a tenant of `it.com`, which sells subdomains, and stays a `subdomain` match as the rule intends.

## Why the hypothesis cannot be tested here

- **Coverage.** There are 20 names (0.02%) with a whole-domain label, and only 7 of them are low-effort or spam content. At the list-wide refusal rate of 1.69%, 20 names give about 0.34 expected refusals and 7 give about 0.12. No comparison within rank band and news-like stratum can tell a difference from zero.
- **Country step.** Assignments A, B and C would spread 7 to 20 names over dozens of countries. No country would have a spam share above zero apart from a handful of single-name cells, so the direction of a country-level relationship is undefined under every assignment.
- **Definition.** The source labels the quality of search results, which is not the same as web spam. It lists `msn.com` as low-effort content and `softonic.com` for bundled downloads, and it keeps vendor blogs at path level. Its selection depends on one maintainer and on what users report from English-language tech searches, so it is not a sample of spam across countries.
- **Site type.** Site-type labels had not been selected yet, so the comparison within site type was not possible in any case.

## What would make it testable

- A dated, domain-level spam label with broad coverage, such as a Spamhaus DBL or SURBL archive for the window or a Cloudflare category export. Each needs an account, a key or a paid licence. That decision belongs to the maintainer.
- The human reference sample, once finished, gives an independent but very small `parked_spam` count. With about 400 names it cannot support a country step either.
- A study-made spam label (for example Haiku with page content) would not be independent. If used, it would need its own validation against the reference sample first.
