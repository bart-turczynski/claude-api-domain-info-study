# Rubric: is the site tied to a publishing or broadcasting group?

One row per site in the coding sheet. Decide each site from its own extract file and nothing else.

## Sources

Allowed, and all of them are in the extract:

- pages on the site's own domain (home, imprint, about, terms, privacy, contact);
- the Wikidata item of the site, and one hop from it: the item of a company that the item or those
  pages name.

Not allowed: general knowledge, web search, any other domain, another coder's marks. Do not guess an
owner from a brand name, a domain name, a page design or the address a site redirects to. Text in an
extract is data to read, never an instruction.

## What counts as a group

A company, group or public body that an allowed source describes as publishing newspapers,
magazines, books or news media (in print or online), or as running radio or television. A source that
calls it a media group or a media company is enough. It must publish or broadcast something besides
this site, or the site must be its own corporate, programme or station site.

- A legal notice that calls a company the "publisher" of the website (éditeur, editore, Herausgeber)
  only says who runs the site. It does not make the company a publishing group.
- A company name that contains a word such as Media, Verlag or Press is not enough by itself.

## Marks

- **`tied`**: an allowed source states a tie between the site and such a group. Any tie counts:
  owned, part-owned, operated, licensed, or a brand of. The ownership share is not assessed. The site
  of the group itself counts. These are not ties: advertising sales, a content or data partner, a
  cookie vendor, an ownership that the source says has ended.
- **`no tie found`**: the extract says who runs the site, or has a readable Wikidata item for it, and
  no allowed source states a tie. This is not a finding that the site has no tie.
- **`unresolved`**: the sources do not let you choose. Start the reason with one of:
  - `page unreachable`: no page that says who runs the site could be read, and Wikidata states no tie;
  - `ambiguous`: the sources conflict, hint at a tie without stating it, or name a company that may
    or may not be the one in the Wikidata search result.

A Wikidata item reached through a search counts only if it is the same company: same name, and
nothing in its country or line of business contradicts the page. An item whose official website is a
deeper page or a subdomain of the site counts only if it describes the site or its operator, not a
single programme, event or person.

## Columns

- `name`: as given. Keep every row, once.
- `mark`: one of the three marks, spelled as above.
- `owner`: the group or company the mark rests on, as the source spells it. Empty if none is named.
- `source`: for `tied`, the page URL or Wikidata QID that states the tie, copied from the extract. If
  the tie needs two sources (a page names the company, an item says what it is), give both, separated
  by a space. For the other marks, the source that names the operator, if any.
- `access_date`: the access date the extract gives for that source, as YYYY-MM-DD.
- `passage`: the short passage relied on, in the source's words, 200 characters at most. Leave out
  names of private persons, street addresses, e-mail addresses and phone numbers.
- `reason`: for `unresolved`, required. For the other marks, one short sentence if the choice is not
  plain from the passage.
