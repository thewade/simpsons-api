**English** | [Français](README.fr.md)

# Simpsons Open API Project

A free, public JSON API for *The Simpsons* (*Les Simpson*), with a particular focus on English, Québec French and European French metadata, international premiere dates and streaming catalogue information.

**[Explore the API](https://api.simpsonseh.com/) · [Episode guide](https://api.simpsonseh.com/episodes/) · [OpenAPI description](https://api.simpsonseh.com/v1/openapi.json)**

An independent sister project of [Simpsons, Eh?](https://www.simpsonseh.com/).

## About the project

The project maintains a structured reference dataset for episodes, seasons, films, shorts, music videos, promotions, commercials and specials. It brings together established metadata and historical research, with particular attention to the distinct Québec and European French versions. Its language and territory model can accommodate additional markets as research expands.

The API is read-only and requires no API key or account. It serves static JSON datasets indexed by record ID. Download a dataset and perform searches or filtering locally; there are no server-side query or per-record endpoints in v1.

## Quick start

```javascript
const response = await fetch('https://api.simpsonseh.com/v1/episodes.json');
if (!response.ok) throw new Error(`HTTP ${response.status}`);
const episodes = await response.json();
console.log(episodes.s01e01.titles.en);
```

```bash
curl -fsSL https://api.simpsonseh.com/v1/episodes.json | jq '.s01e01'
```

## Datasets

All paths below are relative to `https://api.simpsonseh.com/v1/`.

| Endpoint | Contents |
| --- | --- |
| [episodes.json](https://api.simpsonseh.com/v1/episodes.json) | Numbered television episodes and full-length Disney+ exclusives (`sdpeNN`) |
| [seasons.json](https://api.simpsonseh.com/v1/seasons.json) | Television seasons |
| [movies.json](https://api.simpsonseh.com/v1/movies.json) | Films |
| [shorts.json](https://api.simpsonseh.com/v1/shorts.json) | All shorts, with a `category` subtype |
| [music-videos.json](https://api.simpsonseh.com/v1/music-videos.json) | Music videos |
| [promotions.json](https://api.simpsonseh.com/v1/promotions.json) | Promotional productions, with a `category` campaign |
| [commercials.json](https://api.simpsonseh.com/v1/commercials.json) | Commercials |
| [specials.json](https://api.simpsonseh.com/v1/specials.json) | Other specials |
| [manifest.json](https://api.simpsonseh.com/v1/manifest.json) | Published file inventory and checksums |
| [openapi.json](https://api.simpsonseh.com/v1/openapi.json) | Machine-readable API description |

Identifier lookups: [production](https://api.simpsonseh.com/v1/production.json), [TVDB](https://api.simpsonseh.com/v1/tvdb.json), [TMDB](https://api.simpsonseh.com/v1/tmdb.json) and [IMDb](https://api.simpsonseh.com/v1/imdb.json). Some datasets may be incomplete or empty.

The former `disney-plus-episodes.json`, `shorts/tracey-ullman.json` and `shorts/disney-plus.json` paths remain available as compatibility views. New clients should use the canonical aggregates above. Lookup targets now name the canonical dataset, so consumers of lookup maps should update their dataset routing.

## Understanding the data

- Canonical episode identifiers use the project's aired-order convention, not streaming-provider numbering.
- `external_ids` groups typed TVDB and TMDB IDs, such as `tvdb_episode`, `tvdb_season`, `tvdb_movie`, `tmdb_episode` and `tmdb_movie`. Values are positive integers; provider lookup files use their decimal strings as keys.
- TMDB IDs are optional identity references; an episode ID can belong to a separate TMDB series, and a short or special can carry a TMDB movie ID. The API has no runtime dependency on TMDB and does not adopt its episode order, classification or descriptive metadata.
- Language and release territory are distinct: `fr-CA` and `fr-FR` identify language variants, while `CA`, `FR` and `BE` identify markets.
- Release dates describe premieres, not every subsequent broadcast. Each supported language version has a designated home market; its home-market release is retained, and earlier out-of-market releases of the same version may also be listed. See [release coverage](DECISIONS.md#home-market-and-earlier-out-of-market-releases).
- Historical and officially announced dates share the `releases` structure. Compare a date with the current date to identify upcoming releases; announced schedules may change and remain subject to correction.
- Missing information is not evidence of absence. A known dub can be listed without a confirmed date.
- Disney+ fields are dated catalogue observations; they do not guarantee present-day or worldwide availability.

See [data model](DESIGN.md), [editorial decisions](DECISIONS.md) and [streaming metadata](STREAMING.md) for details.

## Sources and contributions

The JSON records in `data/` are the canonical source for published builds. The project compares multiple references, investigates conflicting information and makes corrections as stronger evidence becomes available. `links` identify external reference records associated with a production; optional `sources` provide structured citations for supporting publications, with plain-language claim descriptions where useful. Attribution is added progressively and is not exhaustive. See [sources and methodology](SOURCES.md).

Corrections and additions are welcome in English or French. See [contributing](CONTRIBUTING.md) before submitting changes. For automated contributors, see [AGENTS.md](AGENTS.md).

## Licensing and citation

Original metadata contributions are offered under [CC BY 4.0](LICENSE-DATA.md); project code is [MIT licensed](LICENSE). These licences cover only rights the contributors hold and do not grant rights over third-party material. Public API access is not a blanket licence to redistribute every underlying source.

Please credit the Simpsons Open API Project contributors, link to this repository and identify the version or commit used. See [CITATION.cff](CITATION.cff).

This independent fan project is not affiliated with or endorsed by the owners of *The Simpsons* or Disney+.
