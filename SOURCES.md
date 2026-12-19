# Sources and research methodology

## Approach

The Simpsons Open API Project combines established factual metadata with independent research. Wikipedia provided an initial foundation; additional references and archival records are used to extend, corroborate and correct the dataset.

Every published value should be supportable through one or more references or, for platform-specific information, an identified direct observation. Existing records do not necessarily have exhaustive field-by-field citations. Documentation of new corrections improves progressively as the dataset matures. Agreement among sources is useful but does not establish that they are independent.

For conflicting information, prefer evidence appropriate to the fact being researched: original broadcast records for transmission, contemporaneous listings and announcements for scheduled premieres, and official catalogue observations for platform-specific fields. Assess coverage, dates, identity and context rather than ranking sources mechanically. If the evidence does not resolve a conflict, avoid introducing a speculative correction.

## Principal references

| Reference | Use |
| --- | --- |
| [English Wikipedia](https://en.wikipedia.org/wiki/List_of_The_Simpsons_episodes) | Episode lists, initial numbering and general metadata |
| [Wikidata](https://www.wikidata.org/) | First-class open-data identity and reference records, assessed against their cited sources |
| [French Wikipedia](https://fr.wikipedia.org/wiki/Liste_des_%C3%A9pisodes_des_Simpson) | Francophone titles and release history |
| [Simpsons Park](https://www.simpsonspark.com/) | European French localization and broadcast history; particular acknowledgement is due to its longstanding editorial research |
| [Wikisimpsons](https://simpsonswiki.com/) | Episode identity and production information |
| [The Simpsons Archive](https://www.simpsonsarchive.com/) | Historical episode guides and production references |
| [TheTVDB](https://thetvdb.com/), [TMDB](https://www.themoviedb.org/), [IMDb](https://www.imdb.com/) | Cross-database identity and references |
| [INAthèque](https://catalogue.ina.fr/) | French audiovisual archival notices |
| [BAnQ](https://www.banq.qc.ca/) | Historical Québec publications, including television schedules |
| [CRTC](https://crtc.gc.ca/) | Canadian broadcasting records where available |
| [Disney+](https://www.disneyplus.com/) | Dated streaming catalogue observations |

Other references may be added as research expands. A historical source of some imported streaming IDs is [colinxfleming/simpsons_data](https://github.com/colinxfleming/simpsons_data/tree/721276cad20dcafebd54d4a246187b5ee8d583aa); later direct observations are distinguished by their observation metadata. This attribution does not imply that every imported ID has been independently verified or that upstream rights have been cleared.

## Record-level references and supporting citations

Use `links` for verified first-class reference records associated with the production, such as Wikipedia, Simpsons Park and INA catalogue pages. Use the optional `sources` array for press releases, news, listings, archival records and other publications that support metadata claims. Do not add publisher-specific article keys to `links`, duplicate a first-class reference in `sources` without a distinct evidentiary need, construct URLs from translated titles or assume an article supports a release merely because it mentions the production.

Each source records its publisher, original publication title and descriptive type. An online source also records its URL and the actual date it was consulted; a physical source needs a usable archival or bibliographic locator. Record publication date, language, author or archive URL only when established. Optional `supports` descriptions summarize the claims the source supports in plain language. Keep them concise and accurate; they do not refer to positions or field paths. These fields provide enough structure for a website to format citations without copying source material. See [DESIGN.md](DESIGN.md) for the full shape and validation rules.

Streaming observations follow [STREAMING.md](STREAMING.md). A provider's localized display title is not proof that a corresponding audio dub exists.

## Publication and attribution

Publish canonical metadata, useful supporting citations and major decisions needed to interpret the data. Add attribution progressively for new discoveries, independently researched corrections and significant editorial resolutions; no retrospective provenance audit or exhaustive field-level attribution is required. Detailed research notes, unresolved comparisons, raw archival records and source snapshots are maintained separately in the private research repository. Routine corrections need no separate public audit or discrepancy register.

Credit original references when reusing or correcting information. Do not present another source's research as an independent discovery, or imply that this project is endorsed by any source. Source access and redistribution rights are distinct; see [LICENSE-DATA.md](LICENSE-DATA.md).
