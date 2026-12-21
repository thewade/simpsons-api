[English](CONTRIBUTING.md) | **Français**

# Contribuer

Les corrections, les nouveaux enregistrements et les meilleures références sont les bienvenus, en français comme en anglais. Le projet s’intéresse particulièrement aux renseignements vérifiables sur les diffusions et les versions linguistiques.

## Proposer une correction

1. Identifiez la fiche par son jeu de données et son identifiant (par exemple `episodes/s26e22`). Vérifiez le titre et le code de production afin de ne pas confondre les systèmes de numérotation.
2. Expliquez brièvement la modification proposée et fournissez une référence directe. Pour une première diffusion, précisez la langue, le territoire, la date et la chaîne lorsque ces renseignements sont connus. Distinguez une diffusion annoncée dans une grille horaire d’une diffusion effectivement attestée.
3. Modifiez le fichier `data/<catégorie source>/<id>.json` correspondant; les courts métrages et les productions promotionnelles ont des sous-répertoires. Respectez les clés, l’orthographe, la mise en forme et les autres valeurs existantes. Utilisez l’encodage UTF-8, une indentation de deux espaces et un saut de ligne final. Lorsque vous modifiez une fiche, placez ses clés de premier niveau dans l’[ordre documenté](DESIGN.md#key-order); ne réordonnez pas les fiches que vous ne modifiez pas par ailleurs.
4. Exécutez les vérifications et la génération de l’API disponibles. Indiquez les vérifications effectuées ainsi que tout échec ou outil manquant.
5. Soumettez une demande de fusion ciblée, accompagnée d’un titre neutre et d’une brève explication. Regroupez les corrections étroitement liées, sans changements de mise en forme superflus.

## Preuves et incertitudes

Consultez [SOURCES.md](SOURCES.md) pour la méthodologie et [DESIGN.md](DESIGN.md) pour les conventions. Un lien doit étayer le renseignement proposé, et non simplement mentionner la série. Des sources concordantes ne sont pas nécessairement indépendantes. Pour une observation directe d’une plateforme, précisez le fournisseur et la date d’observation; voir [STREAMING.md](STREAMING.md).

Conservez les fiches de référence externes liées à la production dans `links`. Pour une publication à l’appui, ajoutez au besoin une entrée `sources` avec son titre original, son éditeur, son type descriptif et, si elle est en ligne, la date réelle de consultation. Utilisez au besoin de brèves descriptions `supports` pour préciser les renseignements étayés. Inscrivez les dates officiellement annoncées et crédibles dans `releases` avec les mêmes champs que les dates historiques. Corrigez les calendriers inexacts selon le processus normal; le seul passage d’une date ne nécessite aucune modification. Il n’est pas nécessaire de documenter rétrospectivement chaque champ des fiches existantes.

N’inventez pas les valeurs manquantes et ne proposez pas de modifications en masse sur la seule base d’écarts avec une autre base de données. Si un désaccord ne peut être résolu, communiquez avec les responsables du projet plutôt que de publier un audit comparatif. Un signalement ou une demande de fusion publique peut présenter une correction précise, sans publier de dossier de recherche détaillé ni de documents dont la réutilisation est restreinte.

## Modifications importantes

Discutez des changements de schéma, de numérotation, d’identifiants et des nouveaux jeux de données avant leur mise en œuvre. Les choix éditoriaux importants sont décrits dans [DECISIONS.md](DECISIONS.md); les corrections courantes n’exigent pas de note distincte. Maintenez les deux fichiers README à jour lorsqu’un changement touche l’API publique.

## Droits et attribution

Ne soumettez que du matériel que vous êtes autorisé à fournir. N’incluez pas de résumés protégés, de médias, de sous-titres, de documents privés, de notices intégrales provenant de catalogues tiers, de copies massives de sources ni d’identifiants de connexion. Conservez les mentions de provenance et signalez les restrictions applicables. Les contributions originales aux métadonnées et au code sont soumises respectivement à la [licence des données](LICENSE-DATA.md) et à la [licence du code](LICENSE); celles-ci ne confèrent aucun droit sur les contenus de tiers.
