# Data model and API design

This guide describes the established v1 conventions. The actual records and build validation determine the current supported fields; this document is not a replacement for a machine-readable schema.

## Identity and layout

`data/<dataset>/<id>.json` contains one canonical record per file. The identity is the pair `(dataset, id)`; the file stem and `id` agree.

| Dataset | ID convention |
| --- | --- |
| `episodes` | `sXXeYY` in lowercase, such as `s01e01`, canonical aired order |
| `disney-plus-episodes` | `sdpeNN`, exclusive release order |
| `seasons` | `sNN` |
| `movies` | `movie-YYYY`, based on release or announced release year at creation |
| `shorts/tracey-ullman` | Production code, such as `MG01` |
| `shorts/disney-plus` | Stable lowercase title slug |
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
| `tvdb`, `tmdb`, `imdb` | External IDs stored as strings |
| `releases` | Known premieres or language/market availability |
| `links` | Named reference URLs, or explicitly checked absence |
| `streaming` | Provider-specific observations |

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

`language` is required on release entries. `date`, `country`, `network` and `network_episode_number` are optional when supported. Dates use `YYYY-MM-DD`; `network_episode_number` is a positive broadcaster-specific number, not the canonical episode ID. A verified dub may have an undated release entry. Do not imply an unknown date is zero or a scheduled future broadcast has occurred.

Each supported language version has a designated home market: `en` → `US`, `fr-CA` → `CA`, and `fr-FR` → `FR`. Retain the home-market release for each established version, without inventing a date or an unconfirmed release. Additional out-of-market premieres of the same version may be included when supported evidence establishes that they predate the home-market premiere, including verified streaming releases where applicable. This is a selective release history, not an exhaustive broadcast inventory. See [DECISIONS.md](DECISIONS.md#home-market-and-earlier-out-of-market-releases).

Film `release_date` describes the domestic theatrical release in the original production country. Other releases and premiere screenings may be listed separately. Use `planned_release_date` for announced future film releases.

## Missing values and links

Omit unknown fields. In `links`, `null` is reserved for a destination whose absence has been checked; an omitted link means its status has not been established. Link keys use lowercase letters, digits and underscores. Prefer direct HTTPS references.

`wikipedia` and `wikipedia_fr` identify standalone English and French articles respectively. `simpsonspark` points to the matching episode or relevant record. `ina` is reserved for a notice supporting the recorded French television premiere, not an arbitrary rerun. Keep unrelated or inconclusive observations outside the published data.

## Static API

The build validates source records and produces consolidated JSON objects keyed by ID in the versioned API. Lookup files map external identifiers or production codes to a `{ "dataset": "…", "id": "…" }` reference. The v1 compatibility field `original_air_date`, where generated from releases, represents the earliest dated release, not a new independent observation. The manifest enumerates published files and SHA-256 checksums; the OpenAPI document describes the interface.

Preserve deterministic output ordering, UTF-8 and portable filenames. Changes affecting endpoint names, identity, field types or null semantics require consumer impact review. See [DEPLOYMENT.md](DEPLOYMENT.md) for publication architecture.
