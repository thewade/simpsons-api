# Streaming metadata

Selected factual observations of a streaming catalogue are distinct from canonical episode metadata and historical releases.

## Fields

| Field within `streaming.disney_plus` | Meaning |
| --- | --- |
| `content_id` | Provider's public-facing content identifier |
| `url` | Optional verified direct public-facing link |
| `season`, `episode` | Provider catalogue numbering, where applicable |
| `titles` | Display titles tagged by observed profile/catalogue language |
| `audio_languages` | Observed audio track language tags |
| `subtitle_languages` | Observed subtitle track language tags |
| `observed_at` | Date the values were first observed or last changed |

An unchanged recheck retains the existing `observed_at` date under the current convention. Historical ID-only imports may lack a direct observation date. Do not assign today's date to unverified imported values. A provider exclusive may have `season: "Exclusives"`; films and shorts generally omit provider season/episode numbering.

## Interpretation

Catalogue values reflect the account, region and date of observation, not universal availability. Historical direct observations include the Canadian catalogue. A localized display title does not establish that a corresponding audio dub is offered. Track tags should reflect observed labels rather than assumptions about actual dialogue or subtitle content.

The standard convenience link is `https://www.disneyplus.com/play/<content_id>`. It is not a guarantee of access or playback. Do not invent IDs or playback parameters. Match by reliable identity information, not season and episode number alone. See [DECISIONS.md](DECISIONS.md) for combined releases and canonical identity.

## Publication boundary

Retain only selected factual fields with a legitimate basis for collection and publication. Do not include descriptions, artwork, video, audio, subtitle text, raw manifests, session data, tokens or account information. Collection and redistribution remain subject to applicable rights and provider terms; a factual observation does not remove contractual restrictions. Keep source-specific extraction tools and supporting observations outside the public repository. See [SOURCES.md](SOURCES.md) for historical ID attribution and [LICENSE-DATA.md](LICENSE-DATA.md) for licence scope.
