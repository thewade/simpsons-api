# Editorial and compatibility decisions

This file records decisions that materially affect how consumers interpret or use the dataset. It is not a discrepancy register. Routine factual corrections are made directly to the records.

## Production categories and API version 2

Classification follows original format and purpose. Full-length Disney+ exclusives retain
their `sdpeNN` identifiers in `episodes.json`. All shorts share `shorts.json`, with a
build-generated `category` of `tracey-ullman`, `disney-plus`, `theatrical`,
`political` or `web`. Music videos and promotional productions have separate
datasets; Fortnite crossover shorts are promotions. Political satire takes
precedence over the web platform where a short premiered. External database
types do not set local categories.

This classification is published as `/v2/`, which replaces `/v1/` without a
compatibility period. Compared with v1, `episodes.json` also contains the
`sdpeNN` records, whose shape differs from numbered episodes (for example
`production_codes`, `overall_numbers` and a text Disney+ season label). The
`disney-plus-episodes.json`, `shorts/tracey-ullman.json` and
`shorts/disney-plus.json` files are removed; their records are in `episodes.json`,
`shorts.json`, `music-videos.json` and `promotions.json`. Lookup targets name
those datasets.

## Scheduled releases and source citations

Historical and officially announced future dates use the same `releases` entries with language and country, without status fields or separate release structures. This replaces the single `planned_release_date` field and the separate `planned_releases` array. Consumers can identify upcoming releases by comparing their dates with the current date. Dates may reflect announced schedules and remain subject to correction. A date passing does not itself require a metadata update; inaccurate dates are corrected through normal maintenance. Derived `original_air_date` excludes future dates as of the UTC build date.

Supporting publications use optional structured `sources` entries. `links` remains for first-class external reference records associated with a production. Optional `supports` descriptions identify claims in plain language and remain readable when records are reorganized. Existing records are not required to have exhaustive citations.

## Canonical aired order and platform numbering

TVDB and TMDB identifiers now reside in `external_ids` under type-specific keys. Former top-level `tvdb` values were moved to `tvdb_season` for seasons and `tvdb_episode` for episodes, shorts and the 2007 film's season-zero entry. The 2007 film also has a separate `tvdb_movie` ID. JSON values changed from strings to integers. Provider lookup endpoints retain string keys and continue to resolve the migrated IDs.

Wikidata item IDs are stored as strings in `external_ids.wikidata`. The `links.wikidata` key, which no published record used, is no longer supported.

IMDb title IDs moved from the top-level `imdb` field to `external_ids.imdb` on 2026-12-28, so that every external database ID is in one place. This is a breaking change within v2: the top-level field is no longer published. The `imdb.json` lookup is unchanged.

Numbered television episodes follow the project's aired-order convention. Streaming platforms and external databases may group, omit, combine or reorder episodes. Keep platform numbering within provider metadata and external identifiers in their own fields. Do not renumber canonical episodes merely to match a platform.

## Full-length Disney+ exclusives and season 36

Full-length Disney+ exclusive episodes are represented separately using `sdpeNN` identifiers, rather than interleaved with numbered television episodes. Where one released item contains multiple production-coded parts, keep a single record with `production_codes` and `overall_numbers` preserving the constituent identifiers.

The historical separation changed some season 36 identifiers beginning at `s36e10`. Consumers migrating from the older numbering must rematch by production code, TVDB identifier and title rather than assuming every former ID retained its meaning. This is a compatibility notice, not a complete old-to-new migration map. Preserve or add a verified mapping if needed for downstream migration.

## Shared provider content IDs

A single streaming catalogue item can correspond to multiple separately numbered television episodes. A shared provider ID is therefore not by itself proof of a duplicate canonical record. Preserve distinct canonical identities when justified and represent combined releases consistently with the data model.

## Language is independent of territory

English (`en`), Québec French (`fr-CA`) and European French (`fr-FR`) are distinct language entries. Country codes identify release territories, not language versions. A release outside a version’s home market does not by itself constitute a different language version.

## Home-market and earlier out-of-market releases

Release coverage is anchored to the home market of each supported language version. The current home markets are:

| Language | Home market |
| --- | --- |
| English (`en`) | United States (`US`) |
| Québec French (`fr-CA`) | Canada (`CA`) |
| European French (`fr-FR`) | France (`FR`) |

Retain the home-market release even when another territory received the same version first. If the release is established but its date is unknown, omit the date; do not invent unconfirmed releases.

Earlier out-of-market releases of the same language version may also be included when supported evidence establishes that they predate the home-market release, including verified streaming releases where applicable. For example, an earlier English broadcast on Global in Canada or Sky in the United Kingdom, or an earlier European French broadcast in Belgium, may qualify. Compare dates within the same language version. Do not include later or simultaneous out-of-market releases solely to expand coverage.

The dataset is not an exhaustive inventory of international broadcasts. A missing home-market date does not establish that a foreign release preceded it. Preserve the country and network of each qualifying release separately.

## Canonical versus observed platform titles

Canonical localized titles and the display titles observed on streaming platforms serve different purposes. Preserve provider display titles under `streaming` even when they differ from established localized titles. Do not infer a dub from a translated interface.

## Premiere dates and missing information

A premiere is not synonymous with the earliest record located in an archive. Use the strongest available evidence for the relevant language and market, and omit unestablished dates rather than guessing. A confirmed version can be represented without a date. The dataset evolves as better evidence becomes available.
