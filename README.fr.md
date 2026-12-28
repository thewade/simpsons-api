[English](README.md) | **Français**

# Projet d’API ouverte des Simpson

Une API JSON publique et gratuite consacrée aux *Simpson* (*The Simpsons*), avec une attention particulière aux versions anglaise, québécoise et française, aux dates de première diffusion dans différents pays et aux métadonnées des plateformes de diffusion en continu.

**[Explorer l’API](https://api.simpsonseh.com/?lang=fr-CA) · [Guide des épisodes](https://api.simpsonseh.com/episodes/?lang=fr-CA) · [Description OpenAPI](https://api.simpsonseh.com/v2/openapi.json)**

Un projet indépendant associé à [Simpsons, Eh?](https://www.simpsonseh.com/).

## À propos du projet

Le projet maintient un jeu de données de référence sur les épisodes, les saisons, les films, les courts métrages, les vidéoclips, les productions promotionnelles, les publicités et les émissions spéciales. Il rassemble des métadonnées et des résultats de recherches historiques, en distinguant notamment les versions québécoise et française. Le modèle de données permet d’ajouter d’autres langues et territoires au fil des recherches.

L’API est en lecture seule et ne nécessite ni compte ni clé d’accès. Elle fournit des fichiers JSON statiques indexés par identifiant. La recherche et le filtrage s’effectuent côté client : la version 2 ne propose ni requêtes de recherche côté serveur ni points d’accès propres à chaque fiche.

## Démarrage rapide

```javascript
const response = await fetch('https://api.simpsonseh.com/v2/episodes.json');
if (!response.ok) throw new Error(`HTTP ${response.status}`);
const episodes = await response.json();
console.log(episodes.s01e01.titles['fr-CA']);
```

```bash
curl -fsSL https://api.simpsonseh.com/v2/episodes.json | jq '.s01e01'
```

## Jeux de données

Les chemins ci-dessous sont relatifs à `https://api.simpsonseh.com/v2/`.

| Point d’accès | Contenu |
| --- | --- |
| [episodes.json](https://api.simpsonseh.com/v2/episodes.json) | Épisodes numérotés et épisodes exclusifs de Disney+ (`sdpeNN`) |
| [seasons.json](https://api.simpsonseh.com/v2/seasons.json) | Saisons télévisées |
| [movies.json](https://api.simpsonseh.com/v2/movies.json) | Films |
| [shorts.json](https://api.simpsonseh.com/v2/shorts.json) | Tous les courts métrages, avec une sous-catégorie `category` |
| [music-videos.json](https://api.simpsonseh.com/v2/music-videos.json) | Vidéoclips |
| [promotions.json](https://api.simpsonseh.com/v2/promotions.json) | Productions promotionnelles, avec une campagne `category` |
| [commercials.json](https://api.simpsonseh.com/v2/commercials.json) | Publicités |
| [specials.json](https://api.simpsonseh.com/v2/specials.json) | Autres émissions spéciales |
| [manifest.json](https://api.simpsonseh.com/v2/manifest.json) | Inventaire des fichiers publiés et sommes de contrôle |
| [openapi.json](https://api.simpsonseh.com/v2/openapi.json) | Description de l’API lisible par machine |

Index d’identifiants : [production](https://api.simpsonseh.com/v2/production.json), [TVDB](https://api.simpsonseh.com/v2/tvdb.json), [TMDB](https://api.simpsonseh.com/v2/tmdb.json), [IMDb](https://api.simpsonseh.com/v2/imdb.json) et [Wikidata](https://api.simpsonseh.com/v2/wikidata.json). Certains jeux de données peuvent être incomplets ou vides.

## Comprendre les données

- Les identifiants de référence suivent l’ordre de diffusion retenu par le projet, et non la numérotation d’une plateforme.
- `external_ids` regroupe les identifiants TVDB et TMDB typés (`tvdb_episode`, `tvdb_season`, `tvdb_movie`, `tmdb_episode`, `tmdb_movie`). Les valeurs sont des entiers positifs; les index des fournisseurs utilisent leur représentation décimale comme clé. `imdb` contient l’identifiant d’un titre [IMDb](https://www.imdb.com/) sous forme de chaîne, par exemple `"tt0348034"`. `wikidata` contient l’identifiant d’un élément [Wikidata](https://www.wikidata.org/) sous forme de chaîne, par exemple `"Q277882"`.
- Les identifiants TMDB sont des références d'identité facultatives. L'API ne dépend pas de TMDB à l'exécution et ne reprend ni sa numérotation des épisodes ni ses métadonnées descriptives.
- La langue et le territoire de diffusion sont distincts : `fr-CA` et `fr-FR` désignent les variantes linguistiques, tandis que `CA`, `FR` et `BE` désignent les pays.
- Les dates concernent les premières diffusions ou sorties, et non l’ensemble des rediffusions. Pour chaque version linguistique prise en charge, la sortie dans son marché de référence est conservée. Les sorties antérieures de cette même version dans d’autres marchés peuvent aussi être répertoriées. Voir les [règles de couverture](DECISIONS.md#home-market-and-earlier-out-of-market-releases).
- Les dates historiques et officiellement annoncées partagent la structure `releases`. Comparez une date à la date du jour pour repérer les sorties à venir; les calendriers annoncés peuvent changer et restent sujets à correction.
- L’absence d’une donnée ne signifie pas que celle-ci n’existe pas. Un doublage attesté peut être indiqué sans date connue.
- Les métadonnées de Disney+ sont des observations datées du catalogue; elles ne garantissent pas la disponibilité actuelle ou dans tous les territoires.

Voir le [modèle de données](DESIGN.md), les [choix éditoriaux](DECISIONS.md) et les [métadonnées des plateformes](STREAMING.md) (documentation technique en anglais).

## Sources et contributions

Les fichiers JSON du répertoire `data/` constituent la source de référence pour la génération de l’API. Le projet compare plusieurs sources, examine les informations contradictoires et apporte des corrections lorsque de meilleures preuves sont disponibles. `links` désigne les fiches de référence externes liées à une production; le tableau facultatif `sources` contient des citations structurées de publications à l’appui, avec de brèves descriptions des renseignements étayés lorsque cela est utile. La provenance est documentée progressivement, sans prétendre être exhaustive. Voir les [sources et la méthodologie](SOURCES.md).

Les corrections et les ajouts sont les bienvenus, en français comme en anglais. Consultez les [consignes de contribution](CONTRIBUTING.fr.md). Les agents automatisés doivent également respecter [AGENTS.md](AGENTS.md).

## Licences et citation

Les contributions originales aux métadonnées sont offertes sous licence [CC BY 4.0](LICENSE-DATA.md); le code du projet est sous [licence MIT](LICENSE). Ces licences ne couvrent que les droits détenus par les contributeurs et ne confèrent aucun droit sur les contenus de tiers. L’accès public à l’API ne constitue pas une autorisation générale de redistribuer les données de toutes les sources utilisées.

Veuillez créditer les contributeurs du Projet d’API ouverte des Simpson, fournir un lien vers ce dépôt et indiquer la version ou la révision utilisée. Voir [CITATION.cff](CITATION.cff).

Ce projet indépendant de passionnés n’est ni affilié aux titulaires de droits des *Simpson* ou de Disney+, ni approuvé par ceux-ci.
