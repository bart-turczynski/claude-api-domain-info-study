# Snapshot comparison: `can_fetch` on names shared between stored runs

Paper claim A08. Every endpoint result in the paper comes from one snapshot
(`domaininfo-tranco-PY2NJ`, 2026-11-12/13). Sibling projects stored answers of the same
`domain_info` endpoint on other dates. This note compares `can_fetch` on the names those runs
share. It is a comparison, not a stability claim, and it says nothing about why an answer
differs. No new calls were made.

Written by `python3 -I scripts/snapshot_stability.py study`; do not edit by hand.

## Matching rule

Fixed before any comparison was run.

1. **Host as sent.** Each answer is keyed by the host string the run sent (`name` in an
   `answers.tsv`, `q` in a `domain_info.jsonl`), not by the domain the endpoint echoed.
2. **Case and trailing dot.** The key is that string lower-cased, with surrounding white space
   and one trailing dot removed. `Example.COM.` and `example.com` are one host.
3. **`www.` is kept.** `www.example.com` and `example.com` are two different hosts and are never
   matched to each other. No other rewriting: no scheme, port or path stripping, no
   registrable-domain folding. A string that is not a bare host simply matches nothing.
4. **Errors.** Only an answer counts: HTTP 200 and a `can_fetch` that is true or false (and, in
   an `answers.tsv`, a row marked `final`). A failed attempt, a 429, a non-200 or a body without a
   boolean `can_fetch` is ignored. A host with no answer is not in the run.
5. **Repeated asks.** A host asked more than once in one run (several rows, or several strings
   that fold to one key under rule 2) takes its final successful answer: the last answering row
   in file order. Every stored run appends in the order it asked, so file order is time order.
6. **Pairs.** Runs are compared pairwise, the earlier run as A. A shared host is one with an
   answer in both runs. It agrees when both answers are equal; it flips true→false when A said
   true and B false, and false→true the other way round.
7. **Blindness.** A 400-name reference sample is being labelled blind to `can_fetch`. Flipped
   hosts are counted in the table. A flipped host is listed by name only if it is not a
   reference-sample name (the `name` column of `study/reference/sample.csv` and of
   `study/reference/labelling-*.csv`, keyed as in rule 2); the rest are counted as withheld.

## Inputs

Each file is checked against the sha256 below before it is read; a mismatch stops the script. Paths are given as `project:path inside it`. Read-only, no network.

**`agentview-2026-10-31`** (agent-view-study): Tranco top 3,000 of 2026-10-31 plus about 850 other probes; endpoint `https://claude.ai/api/web/domain_info`; asked 2026-10-31.

- `agent-view-study:data/domain_info.jsonl`  
  `6a785b7d3af4f6643a87e239c44c7e9ec65d728046e035d1ea5b9a33c95e19dc`
- `agent-view-study:data/tranco-top3000.csv`  
  `a1a013401008cff1a6e04a40c048752ae0fcf9215f6385a01025eb16a1336f1a`

No per-row time: the repository gives the date. Its answers leave out 150 phishing hostnames whose source does not allow sharing them.

**`domaininfo-2026-11-10`** (news-ai-access-study): news publisher hosts and roots; endpoint `https://api.anthropic.com/api/web/domain_info`; asked 2026-11-10/11.

- `news-ai-access-study:data/raw/domaininfo-2026-11-10/answers.tsv`  
  `fd28ba9089b6346ab82db79e3acf345d5e6168e08e325109322a4e861c57bbe1`
- `news-ai-access-study:data/raw/domaininfo-2026-11-10/names.tsv`  
  `c7bda17a4790205683e4c2ebc4f246bdc33885fcb16aa369ece4d546ab5d9b25`
- `news-ai-access-study:data/raw/domaininfo-2026-11-10/run.dcf`  
  `675e8a8b489ae14f34812dcf758fccfbb76ae746d4c74ae68fd2b1a634d09e3d`
- matched against the committed manifest `news-ai-access-study:data/raw/domaininfo-2026-11-10.sha256`

**`domaininfo-tranco-PY2NJ`** (claude-api-domain-info (this study)): Tranco PY2NJ top 100,000; endpoint `https://api.anthropic.com/api/web/domain_info`; asked 2026-11-12/13.

- `claude-api-domain-info:data/raw/domaininfo-tranco-PY2NJ/answers.tsv`  
  `d0c09a1a5e2571900b74b2f82800bc65410d901e2b43c55f330d7d9ae9862d7f`
- `claude-api-domain-info:data/raw/domaininfo-tranco-PY2NJ/names.tsv`  
  `c0d016f189f0aa8fe65401f0797370c833398028600f7007fc3fd873797943a5`
- `claude-api-domain-info:data/raw/domaininfo-tranco-PY2NJ/run.dcf`  
  `8fb3d13fe185998796b5970b965e4d8f710c0e17e603a2eb1f4340ea5b3423ad`
- `claude-api-domain-info:data/derived/domaininfo-names.csv`  
  `da0a24ad5739af7da5b0b2e49efafba148410ebabacc5ebb32732d7b25924512`
- matched against the committed manifest `claude-api-domain-info:data/derived/domaininfo.sha256`

The raw run has no committed hash manifest (`data/raw/` holds none for it); its three files are pinned here, `names.tsv` matching `names_sha256` in `run.dcf`. The per-name table must carry the same answer for every host as the raw run, or the script stops.

**`domaininfo-steinacker-2026-11-25`** (news-ai-access-study): Steinacker/Olsztyn news hosts and roots; endpoint `https://api.anthropic.com/api/web/domain_info`; asked 2026-11-25.

- `news-ai-access-study:data/raw/domaininfo-steinacker-2026-11-25/answers.tsv`  
  `cffba1a49c2ef116f7427dcd4b43340ba9af116f6f12a92a6e09f0a17848b9ed`
- `news-ai-access-study:data/raw/domaininfo-steinacker-2026-11-25/names.tsv`  
  `ce47a165eb174cb51c6df91113b03c3edcd091c5c450ea24d2d2d6c2f53c1e9c`
- `news-ai-access-study:data/raw/domaininfo-steinacker-2026-11-25/run.dcf`  
  `17731a354f5306241dd7cfd022de694b4adf18197c541281e9f02207ab6e83ea`
- matched against the committed manifest `news-ai-access-study:data/raw/domaininfo-steinacker-2026-11-25.sha256`

Reference sample (rule 7), read from this repository and pinned; every `study/reference/labelling-*.csv` must hold only its names. A flip is withheld when its host is a sample name or a `www.` form, subdomain or parent of one.

- `study/reference/sample.csv`  
  `9fd035774b8716799afae8e6e88c962a3b14b4637c4117a8d00055f1a57feb21`

## Runs

| run | dates | asks | not an answer | hosts answered | of them repeated | true | false |
|---|---|--:|--:|--:|--:|--:|--:|
| `agentview-2026-10-31` | 2026-10-31 | 3862 | 0 | 3860 | 1 | 3676 | 184 |
| `domaininfo-2026-11-10` | 2026-11-10/11 | 49913 | 0 | 49913 | 0 | 46866 | 3047 |
| `domaininfo-tranco-PY2NJ` | 2026-11-12/13 | 100000 | 0 | 100000 | 0 | 98308 | 1692 |
| `domaininfo-steinacker-2026-11-25` | 2026-11-25 | 8154 | 0 | 8154 | 0 | 6846 | 1308 |

`agentview-2026-10-31`: 3000 of its 3860 hosts are on its Tranco top-3,000 list; the rest are other probes, kept as sent (rule 3).

## Pairwise table

Also in `study/snapshot-stability.csv`. A is the earlier run. Flips true→false: A true, B false.

| run A | dates A | run B | dates B | shared | agree | agree true | agree false | true→false | false→true | flips withheld |
|---|---|---|---|--:|--:|--:|--:|--:|--:|--:|
| `agentview-2026-10-31` | 2026-10-31 | `domaininfo-2026-11-10` | 2026-11-10/11 | 227 | 226 | 141 | 85 | 0 | 1 | 0 |
| `agentview-2026-10-31` | 2026-10-31 | `domaininfo-tranco-PY2NJ` | 2026-11-12/13 | 3250 | 3249 | 3090 | 159 | 0 | 1 | 0 |
| `agentview-2026-10-31` | 2026-10-31 | `domaininfo-steinacker-2026-11-25` | 2026-11-25 | 149 | 149 | 107 | 42 | 0 | 0 | 0 |
| `domaininfo-2026-11-10` | 2026-11-10/11 | `domaininfo-tranco-PY2NJ` | 2026-11-12/13 | 3635 | 3635 | 2840 | 795 | 0 | 0 | 0 |
| `domaininfo-2026-11-10` | 2026-11-10/11 | `domaininfo-steinacker-2026-11-25` | 2026-11-25 | 3948 | 3948 | 2886 | 1062 | 0 | 0 | 0 |
| `domaininfo-tranco-PY2NJ` | 2026-11-12/13 | `domaininfo-steinacker-2026-11-25` | 2026-11-25 | 1489 | 1489 | 1166 | 323 | 0 | 0 | 0 |

## Flipped hosts

2 flips in all pairs; 0 of them are reference-sample hosts and are withheld (counted above, not named). The others:

| host | run A | A | date A | run B | B | date B |
|---|---|---|---|---|---|---|
| `ouest-france.fr` | `agentview-2026-10-31` | false | 2026-10-31 | `domaininfo-2026-11-10` | true | 2026-11-10 |
| `ouest-france.fr` | `agentview-2026-10-31` | false | 2026-10-31 | `domaininfo-tranco-PY2NJ` | true | 2026-11-12 |

## Paragraph for the paper

All endpoint results in this paper come from one snapshot, asked on 2026-11-12/13. Stored answers of the same `domain_info` endpoint from 3 other runs (`agentview-2026-10-31` asked it through claude.ai), asked between 2026-10-31 and 2026-11-25 for other projects, share hosts with it. Matching each host as sent (case and a trailing dot folded, `www.` kept, last successful answer per host), the snapshot shares 3,250 hosts with the run of 2026-10-31 (`agentview-2026-10-31`), of which 3,249 agree and 1 differs (0 true→false, 1 false→true, earlier run first); 3,635 hosts with the run of 2026-11-10/11 (`domaininfo-2026-11-10`), of which 3,635 agree and 0 differ; 1,489 hosts with the run of 2026-11-25 (`domaininfo-steinacker-2026-11-25`), of which 1,489 agree and 0 differ. This compares answers on shared hosts only and does not say why an answer differs; no flipped host is a reference-sample name (study/snapshot-stability.md).
