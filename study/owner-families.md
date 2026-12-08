# Owner families: Tranco names grouped by organization

Written and committed before any code or run. The probe (`probe-20261113.md`, finding 4) found refused names that are sister, legacy or support domains of one organization (`transfermarkt.*`, `nyt.com`/`nyti.ms`, `redditstatic.com`/`redd.it`, `guardian.co.uk`/`guardianapis.com`). If refusals are set per organization, counting per name overweights organizations that own many names. This rule groups the 100,000 names into families from fixed rules, so the block share can be counted both ways. It says nothing about why a name is refused, and it does not change the breakdown's unit of analysis: that stays the maintainer's choice. Code: `scripts/owner_families.py`.

Two family columns, never merged into one: a **label family** (same name under several endings, plus the static/CDN pattern) and a **Wikidata family** (the names under one parent organization; see below). The summary also reports their union, as a third view; the per-name file keeps them apart.

The families are built from every name in the list, never from the refused names alone, and no rule, list or threshold below was chosen by looking at which names are refused.

## Registrable domain: a pinned Public Suffix List

- Source: the Public Suffix List (`https://publicsuffix.org/list/public_suffix_list.dat`), downloaded once into `data/raw/psl-<YYYYMMDD>/public_suffix_list.dat` with a `fetch.json` (URL, time, sha256). Git keeps `data/raw/psl-<YYYYMMDD>.sha256`. Every later build reads that stored copy; the list is never fetched again for a build.
- Only the ICANN section is used (between `===BEGIN ICANN DOMAINS===` and `===END ICANN DOMAINS===`). The PRIVATE section lists names whose owner hands out subdomains to others (`blogspot.com`, `github.io`); the Tranco name itself is still one organization's name, so it keeps its own label (`blogspot`).
- The split follows the PSL algorithm: an exception rule (`!`) wins; else the longest matching rule, a wildcard (`*.`) rule matching any one label; an unlisted ending is a one-label suffix. Rules in Unicode are compared in their ASCII (punycode, `xn--`) form, label by label; names are compared lowercased as Tranco gives them (punycode stays punycode).
- One leading `www.` label is dropped first (32 names). `www.gov.uk` becomes `gov.uk`.
- A name that is itself a public suffix after that (`gov.uk`, `co.uk`) has no registrable domain and no label: it joins no label family. It can still join a Wikidata family.
- The **label** of a name is the label just left of its public suffix: `transfermarkt` for `transfermarkt.co.uk`, `google` for `news.google.com`.

## Label families

- Names with the same label form one family, whatever their endings or extra labels: `transfermarkt.de`, `transfermarkt.co.uk` and `transfermarkt.technology`; `google.com` and `news.google.com`.
- Static/CDN pattern, fixed before the run and the only pattern: a label of the form `<stem>(static|media|cdn|img|apis|assets|usercontent)`, with a non-empty stem, is linked to the label `<stem>` when at least one name in the list has that label. `guardianapis.com` joins `guardian.co.uk`; `redditstatic.com` and `redditmedia.com` join `reddit.com`. The pattern is applied once, to a name's own label (no repeated stripping); no hyphen form; the linked labels and everything they link form one family. No hand list of support or short-link domains exists: short links such as `nyti.ms` and `redd.it` have another label, so they join only through Wikidata or stay single.
- No stop-list. A short or generic label (`archive`, `t`, `my`, `news`, `bet`) groups unrelated owners. `archive.org` and `archive.org.au` (separate organizations, both allowed) fall into the `archive` family with the `archive.*` mirrors; this rule keeps them there and the hand look records it as a false merge, instead of patching the rule after seeing the outcome.
- Family id: `L:<label>`, the shortest label of the family (alphabetical on a tie). A label shared by one name only, with no pattern link, is no family (empty cell).

## Wikidata families

Revised on 2026-11-14, before the revised code or run, from what the first rule produced; the first rule is kept below. The hand look of the first rule (`owner-families-check.md`, 2026-11-13) found 14 wholly or partly false merges among the 50 largest families, the worst a 2,726-name family joined through shareholder statements (P127) on listed companies. Simulations on the stored owners run, made while choosing this rule, showed that dropping asset-manager owners leaves a family of about 2,400 names, and that P749 alone, still chained, still merges unrelated companies, mostly through correct parent statements chained across list names (an 89-name Microsoft family also held `cnn.com`, `ebay.com` and `vimeo.com`). The revision changes the family definition: a family is the names under one immediate parent organization. It is not chosen for a target family size. The simulation of this rule without the state drop gave a largest family of 47 names and about 3,700 names in about 1,200 families; those figures were seen before this text was written.

- Items: each name's `wd_qids` from `data/derived/wikidata-columns.csv` (the `root`-only P856 run of 2026-11-13, the same item set as the item-facts run `wikidata-facts-20261113`). The fetch refuses a columns file whose sidecar does not equal the P856 run record, as `wikidata_facts.py` does.
- Property: P749 parent organization only, truthy values by the item-facts truthy rule (deprecated dropped; preferred, if any, else normal; value snaks only). P127 owned by is not used: it holds shareholders and asset managers as well as controlling owners. The owners run still stores both, and `wd_owners` no longer lists P127 values.
- State parents dropped: a P749 value is dropped when that item has a truthy P31/P279* path to state (Q7275), government (Q7188), executive branch (Q35798) or ministry (Q192350). The four classes are the ones fixed for the first follow-up proposal, before this rule; they are not changed after seeing its result. Universities, public broadcasters, agencies and other bodies are kept. The classes come from a separate WDQS run, `data/raw/wikidata-owner-classes-<YYYYMMDD>/`, asking about every P749 value of the matched items; git keeps its `.sha256`.
- A name's **parents**: the kept P749 values of all its items, united. One hop: a parent's own parent is never asked.
- A name's **key**, in this order:
  1. exactly one parent: that parent (basis `parent`);
  2. several parents: no key, the name is in no family (basis `several-parents`);
  3. no parent: an item of the name is an **anchor** when it is some name's key under step 1. Exactly one anchor: that anchor (basis `anchor`), so `microsoft.com` (item Microsoft, no parent) joins `github.com` (parent Microsoft). No anchor: its lowest-numbered item (basis `item`), so names sharing that item meet. Several anchors: no key (basis `several-anchors`).
- A family is the names with one key, two or more of them. Keys are never chained: a name whose parent has its own parent joins its parent's other children, not its grandparent's. Genuine multi-level organizations are split: `youtube.com` (one item's parent is Google LLC) and `google.com` (items Google Search and another, with no parent) land in different families. A name matched to items under different parents is in no family.
- Redirected items (`owl:sameAs`) are not followed and have no parents; items with no row have none either; both are counted. Parent QIDs are taken as stated: a redirected parent is not resolved.
- Family id: `W:<key>`. Parent labels (English, else `mul`) are fetched for the hand look only.

### First rule (2026-11-13, replaced)

P127 and P749 values united as an item's owners; two names linked when they share an item, share an owner, or one name's item is the other's owner; a family was a connected set of linked names, id the item or owner shared by most of its names.

## Large families

A family of more than 50 names (label or Wikidata) is flagged as large. It stays in the per-name file; the summary reports each view twice, once with large families kept and once with them dissolved into single names, and the hand look reads them. For the combined view, the large label and Wikidata families are dissolved before the union, and a combined family still above 50 names is dissolved too; the large-family counts of the combined view are those of the union with nothing dissolved.

## Outputs

- Per-name file `data/derived/owner-families.csv` (gitignored; git keeps `data/derived/owner-families.sha256`, sha256sum lines of it and its sidecar), one row per name of the columns file, in its order: `rank, domain, registrable, label, family_label, n_label, wd_qids, wd_owners, wd_basis, family_wd, n_wd`. `wd_owners` is the `;`-joined kept parents of all the name's items, sorted; `wd_basis` is how its key was chosen (`parent`, `anchor`, `item`, `several-parents`, `several-anchors`; empty with no item). `n_label` and `n_wd` are the family size, empty with no family. Its `.json` sidecar records the PSL copy, the owners run, the parent-classes run, the columns file and counts.
- Summary `study/owner-families.csv`: one row per view (`label`, `wikidata`, `combined`, the union of the two) and large-family handling (`kept`, `dissolved`). Names and refusals come from `data/derived/domaininfo-names.csv` (`can_fetch` `false` is refused). Columns, after the three run names (owners, parent classes, PSL): names, refused, refused share per name; families, names in families, refused names in families; families with any refused name, with all refused, split (some refused, some not); large families and their names; units (families plus names in no family), and the refused share per unit three ways: a unit counts as refused when any name is, when all are, and the mean of its names' refused share. Run names come from the stored runs, never the clock.
- Hand look `study/owner-families-check.md`: the 50 largest families across both columns read by hand, with false merges recorded, not patched; and the list of split families.
- Rebuild: `columns` and `summary` rerun from the hashed raw runs must give byte-identical files.
