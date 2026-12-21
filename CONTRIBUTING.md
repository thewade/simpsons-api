**English** | [Français](CONTRIBUTING.fr.md)

# Contributing

Corrections, new records and better references are welcome in English or French. The project is especially interested in independently verifiable broadcast and localization information.

## Propose a correction

1. Identify the record by dataset and ID (for example, `episodes/s26e22`). Check its title and production code to avoid confusing numbering systems.
2. Explain the proposed change briefly and provide a direct reference supporting it. For a premiere, identify the language, territory, date and broadcaster where known. A historical listing can support a scheduled broadcast; distinguish that from evidence of actual transmission.
3. Edit the relevant `data/<source category>/<id>.json` file; shorts and promotions have subtype directories. Preserve established keys, spelling, formatting and unrelated values. Use UTF-8, two-space indentation and a final newline. When you edit a record, arrange its top-level keys in the [documented order](DESIGN.md#key-order); do not reorder records you are not otherwise changing.
4. Run available validation and API build checks. State what was run and report any failures or unavailable tooling.
5. Submit a focused pull request with a neutral title and a concise explanation. Group closely related corrections; avoid unrelated formatting changes.

## Evidence and uncertainty

See [SOURCES.md](SOURCES.md) for methodology and [DESIGN.md](DESIGN.md) for data conventions. A link should support the proposed fact, not merely mention the series. Multiple references can corroborate a value, but agreement does not necessarily mean independence. For direct streaming observations, identify the provider and observation date; see [STREAMING.md](STREAMING.md).

Keep first-class production reference pages in `links`. For a supporting publication, add an optional `sources` entry with its original title, publisher, descriptive type and an actual access date for online material. Use optional, concise `supports` descriptions to identify the claims it backs. Put credible officially announced dates in `releases` using the same fields as historical dates. Correct inaccurate schedules through normal metadata maintenance; the passage of a date alone needs no edit. Existing records do not need retrospective field-level citations.

Do not guess unknown values or submit bulk changes based only on differences with another database. If a disagreement cannot be resolved, contact the maintainers rather than creating a public source audit. A public issue or PR can report a specific proposed correction without publishing extensive comparative notes or restricted source materials.

## Larger changes

Discuss schema changes, numbering, identity changes and new datasets before implementation. Significant editorial decisions belong in [DECISIONS.md](DECISIONS.md); routine corrections do not require a documentation entry. Keep the two READMEs aligned when changing public API behavior.

## Rights and attribution

Submit only material you may contribute. Do not include copyrighted summaries, media, subtitles, private records, full third-party catalogue notices, source dumps or credentials. Preserve attribution and disclose relevant source restrictions. Contributions to original metadata and code are subject to the respective [data licence](LICENSE-DATA.md) and [code licence](LICENSE); these do not transfer third-party rights.
