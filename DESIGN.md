# Data model and API design

This guide describes the established v2 conventions. The actual records and build validation determine the current supported fields; this document is not a replacement for a machine-readable schema.

## Identity and layout

Each canonical record is stored in a JSON file whose stem matches its `id`. The public identity is the pair `(dataset, id)`.
Source records are organized by original format and purpose. Full-length Disney+
exclusives are in `data/episodes/` with their `sdpeNN` IDs. Shorts live under
`data/shorts/{tracey-ullman,disney-plus,theatrical,political,web}/` and are
combined into `shorts.json`; the build adds `category` from the source directory.
Promotions are separate from conventional commercials and music videos have their
own dataset. Political satire takes precedence over original web platform.
Subsequent streaming availability does not change a production's classification.

| Dataset | ID convention |
| --- | --- |
| `episodes` | `sXXeYY` in lowercase, such as `s01e01`, canonical aired order; `sdpeNN` for full-length Disney+ exclusives |
| `seasons` | `sNN` |
| `movies` | `movie-YYYY`, based on release or announced release year at creation |
| `shorts` | Tracey Ullman production codes such as `MG01`; otherwise stable lowercase title slugs |
| `music-videos` | Stable lowercase title slug |
| `promotions` | Stable lowercase title slug |
| `commercials` | Verified production code |
| `specials` | Stable lowercase title slug |

Keep identifiers stable across title changes, rescheduling and provider renumbering. Do not use external database IDs as internal record IDs. Major identity changes require a documented migration; see [DECISIONS.md](DECISIONS.md).

## Common fields

| Field | Meaning |
| --- | --- |
| `id` | Required record identifier |
| `titles` | Nonempty object keyed by BCP 47 language tags |
| `production_code` | Verified production identifier, if applicable |
| `production_codes` | Multiple production parts of a single combined record |
| `overall_number` / `overall_numbers` | Series numbering, where established |
| `original_aspect_ratio` | Original presentation format, not platform playback format |
| `external_ids` | Typed TVDB and TMDB IDs stored as positive integers, and the IMDb and Wikidata IDs stored as strings |
| `releases` | Known premieres and officially scheduled territorial releases |
| `links` | First-class external reference records, or explicitly checked absence |
| `sources` | Optional supporting publications and archival citations |
| `streaming` | Provider-specific observations |
| `category` | Build-generated shorts subtype or promotion campaign |

`external_ids` accepts `imdb`, `tvdb_episode`, `tvdb_season`, `tvdb_movie`, `tmdb_episode`, `tmdb_movie` and `wikidata`. Use the external database's record type, which may differ from this project's dataset. The 2007 film, for example, has both a TVDB episode entry and a TVDB movie entry. Omit unknown IDs. Provider lookup files (`tvdb.json`, `tmdb.json`) keep decimal-string keys for JSON compatibility and point to the canonical dataset and ID.

An external `tmdb_episode` may belong to a TMDB series other than series 456. Disney+ shorts catalogued by TMDB as movies use `tmdb_movie`, even when this project groups them with shorts, specials or Disney+ exclusive episodes. These identifiers never imply a change to the local classification.

`imdb` is the title ID, such as `"tt0348034"`, not a URL; its page is `https://www.imdb.com/title/` followed by the ID. The `imdb.json` lookup uses the title ID as its key.

`wikidata` is the item ID, such as `"Q277882"`, not a URL; its page is `https://www.wikidata.org/wiki/` followed by the ID. Each item belongs to one record. Parts of a two-part episode use the item for that part, and a combined record uses the combined item. The `wikidata.json` lookup uses the item ID as its key.

TMDB identifiers are optional external identity references. They do not determine canonical record IDs, episode order, classifications, titles or release dates. Do not store TMDB season or episode sequence numbers, descriptions, artwork or ratings in these records.

### Key order

Source records use this top-level key order, omitting absent fields:

1. `id`
2. `overall_number` or `overall_numbers`
3. `titles`
4. `production_code` or `production_codes`
5. `original_aspect_ratio`
6. `releases` (and `release_date` or `original_air_date` where a dataset permits them)
7. `external_ids`, with `imdb` first when present
8. `links`
9. `streaming`
10. Other dataset-specific fields, such as `amazon_listings`
11. `sources`
12. `legacy`

The order only aids reading and review; the build sorts keys in the published API, so consumers must not rely on it. Many existing records predate this convention. Apply it to a record when that record is edited for another reason, and keep nested objects in their existing order. Do not reorder unrelated records or make order-only changes in bulk.

Tracey Ullman shorts and commercials use their production code as ID. Do not assign speculative production codes. Where a verified external identifier legitimately represents a combined item, preserve the relationship without silently creating an ambiguous lookup. Consult the validator and existing combined records before altering them.

The original aspect ratio for numbered episodes follows the established transition from `4:3` through `s20e09` to `16:9` from `s20e10`; Disney+ exclusives use `16:9`. Do not use a remaster's ratio to overwrite original presentation.

## Languages, countries and releases

Language tags follow [BCP 47](https://www.rfc-editor.org/info/bcp47); countries use uppercase ISO 3166-1 alpha-2 codes. Preserve the dataset's existing `en` tag rather than mass converting it to `en-US`. A language tag is not a country or a guarantee of where a version aired.

Example of the structure of a release entry (actual premiere example):

```json
{
  "language": "en",
  "date": "2015-05-17",
  "country": "US",
  "network": "FOX"
}
```

`language` is required on release entries. `date`, `country`, `network` and `network_episode_number` are optional when supported. Dates use `YYYY-MM-DD`; future dates are allowed when officially announced. Historical and announced releases use the same structure, without a status field. `network_episode_number` is a positive broadcaster-specific number, not the canonical episode ID. Omit `network` for theatrical releases unless a relevant network or platform is actually involved. A verified dub may have an undated release entry. Dates may reflect announced schedules and remain subject to correction; their presence alone does not establish that a screening or dub occurred. A date passing does not itself require a metadata edit.

Each supported language version has a designated home market: `en` → `US`, `fr-CA` → `CA`, and `fr-FR` → `FR`. Retain the home-market release for each established version, without inventing a date or an unconfirmed release. Additional out-of-market premieres of the same version may be included when supported evidence establishes that they predate the home-market premiere, including verified streaming releases where applicable. This is a selective release history, not an exhaustive broadcast inventory. See [DECISIONS.md](DECISIONS.md#home-market-and-earlier-out-of-market-releases).

Film `release_date` describes the completed domestic theatrical release in the original production country. Territorial theatrical releases, including officially scheduled future dates, belong in `releases` under the same language and home-market policy as other releases. The former single `planned_release_date` field and separate `planned_releases` array are unsupported.

## Missing values, links and sources

Omit unknown fields. Reserve `links` for recognized external reference records directly associated with a production, such as Wikipedia articles, Simpsons Park pages and INA notices. Existing `simpsons_archive`, `simpsonswiki` and `tvdb_movie` references also qualify. News articles, press releases and individual announcements belong in `sources`, not publisher-specific link keys. In `links`, `null` is reserved for a destination whose absence has been checked; an omitted link means its status has not been established. Links use direct HTTPS URLs.

`sources` is an optional, nonempty array when present. Each object requires `publisher`, the publication's original `title`, and a descriptive `type`: `press_release`, `news_article`, `television_listing`, `archival_record`, `official_website`, `reference_database` or `print_publication`. Online sources require an HTTPS `url` and a full `accessed_at` date documenting an actual consultation. Physical sources instead require a `locator` sufficient to locate the item; if an `archive_url` is supplied, record its actual access date. Optional fields are `published_at`, `language`, `author`, `archive_url`, `locator` and `supports`. Use `YYYY-MM-DD` for access dates and `YYYY`, `YYYY-MM` or `YYYY-MM-DD` for publication dates according to the known precision. Do not infer missing citation details.

`supports` is an optional array of nonempty, human-readable claim descriptions, such as `English title`, `Québec French title` or `French release date`. These descriptions are free text, not field paths or a controlled vocabulary. A citation without `supports` remains a record-level reference. Sources are retained in the generated API, allowing clients to render readable citations. Attribution is added progressively; existing records do not require exhaustive field-level citations.

`wikipedia` and `wikipedia_fr` identify standalone English and French articles respectively. `simpsonspark` points to the matching episode or relevant record. `ina` is reserved for a notice supporting the recorded French television premiere, not an arbitrary rerun. Keep unrelated or inconclusive observations outside the published data.

## Static API

The build validates source records and produces consolidated JSON objects keyed by ID in the versioned API. Lookup files map external identifiers or production codes to a `{ "dataset": "…", "id": "…" }` reference. The derived field `original_air_date`, where generated from releases, represents the earliest recorded release dated on or before the UTC build date, not a new independent observation. Future dates are excluded until their date passes. A date that later proves inaccurate is corrected through normal metadata maintenance. The manifest enumerates published files and SHA-256 checksums; the OpenAPI document describes the interface.

Preserve deterministic output ordering, UTF-8 and portable filenames. Changes affecting endpoint names, identity, field types or null semantics require consumer impact review. See [DEPLOYMENT.md](DEPLOYMENT.md) for publication architecture.
