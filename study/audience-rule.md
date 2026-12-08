# Audience rule, version 1

Written and committed before its first run.

## What "audience" means here

CrUX gives, per origin and country, only a popularity-rank bucket (1000, 5000, 10000, ...). It gives no traffic share. So the audience of a site is read as **the countries where it ranks best**. This is a proxy: a site can rank best in a country because of a small, dense user base there.

Audience country is kept separate from origin country (where the publisher is based) and from language.

## Rule

For each Tranco name, from `data/raw/crux-country-202610/crux_country.csv.gz`:

1. No CrUX country list for the name: `audience_class = none`, no countries.
2. Let the best bucket be the smallest `best_rank` over all countries, and the best-bucket countries those at it.
   - 3 or fewer best-bucket countries: `audience_class = narrow`; `audience_countries` is those countries.
   - 4 or more: `audience_class = broad`; no audience countries.

Why 3: a name that tops the list in a handful of countries reads as aimed at them; once the tie reaches 4, no single country can be called the audience. This threshold is a first guess, not measured. The pilot probe (approximate, scoring code not kept) found no knee between N=20 and N=80 when judged against Wikidata origin country, which cannot choose N. The reference sample is what can.

## Known weakness, to be measured and not patched

A global site whose best bucket happens to be reached in 1 to 3 small countries is labelled `narrow` (epam.com gives AM, GE, HU). To make this visible the table reports, inside `narrow`, how many names are present in more than 30 countries. The rule is not changed for it in this version.

## Report

For each audience country: names, names with `can_fetch` false, share. A name with two or three audience countries counts once in each, so country rows do not sum to the number of narrow names. Rows with fewer than 20 names are flagged. Group totals (`narrow`, `broad`, `none`, narrow names present in more than 30 countries, and the overall total) go to `study/audience-groups.csv`; the script warns when the total is not the whole list.

## Hand check

About 50 names are read against the rule: a spread over narrow and broad, with every narrow name present in more than 30 countries over-represented. Disagreements are listed in `study/audience-check.md`.

## Human reference label (2026-11-24)

The hand-labelled reference sample (`reference/README.md`) records audience as the labeller reads it from the site, in three columns:

- `audience_class_human`:
  - `narrow`: aimed at 1 to 3 countries.
  - `regional`: aimed at a named region.
  - `broad`: aimed at 4 or more countries, or worldwide.
  - `unknown`.
- `audience_countries_human`: up to 3 ISO 3166 alpha-2 codes. For `narrow` these are the audience. For `regional` and `broad` they are optional focus countries, such as `eg` for an Egypt-centred site aimed at the Arab world.
- `audience_region_human`: 1 or 2 regions, for `regional` only, from a fixed list: `arab`, `gulf`, `maghreb`, `latam`, `hispanic`, `lusophone`, `francophone`, `anglo`, `dach`, `nordic`, `benelux`, `baltic`, `balkans`, `cis`, `eu`, `africa` (sub-Saharan), `south-asia`, `southeast-asia`, `cee` (Central and Eastern Europe), `east-asia`, `oceania`. The last three were added after the first 101 labels, none of which used them. The rule above was settled partway through the first pass (at order 15, kcrw.com); the first-pass `broad` rows were not re-checked against it. A region is recorded as named and is not expanded into countries.

**Narrow unless international.** A site aimed at one country is `narrow` to that country, which is usually but not always its home country (a Cyprus-registered site written only for Russian readers is `ru`). It stays narrow unless it has an explicit international layer: editions for several countries, international shipping or pricing, or a statement that it serves the world. Language editions alone are not one, since audience is kept apart from language: a Swiss site in German, French and Italian is `ch`. Being large, famous or in English is not enough: kcrw.com, a Los Angeles public radio station heard worldwide online, is `us`. A labeller uses `unknown` only for a site that gives no evidence; adjudication may still leave an unresolved case `unknown` (labels.md). The rule keeps the label repeatable: without it, any large US site would be a coin flip between `narrow` and `broad`.

**Adult sites are the exception:** `broad` by default; a clear local marking (a script or language tied to a place, or plain one-country targeting) gives the best-fitting country or region instead (`reference/README.md`, "Adult audience").

Against rule v1, which has only `narrow` and `broad`, a `regional` label counts as broad, since a region covers more than 3 countries, except `dach` and `benelux`, which name exactly 3 and count as narrow. The regional answers are kept, though, so a later rule can be checked against them.
