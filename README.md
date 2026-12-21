# Nettoyeur 9000

Plugin Calibre d'entretien de bibliothèque : normalisation des titres/auteurs,
détection dynamique des séries, nettoyage des tags, déduplication et outils Kobo.

## Fonctionnalités
- **Purge optionnelle des formats MOBI/PRC redondants** : suppression sécurisée (décochée par défaut) des fichiers `.mobi` et `.prc` non chiffrés (vérification de l'en-tête PalmDOC `rec0 + 0x0C`) uniquement lorsqu'un `.epub` source est déjà présent sur le livre, tout en préservant `100 %` des fichiers Amazon `AZW`/`AZW3`.
- **Fusion canonique des séries & détection des conflits de tomes** : regroupement automatique en `O(N)` des séries scindées par une variante d'article initial (`Le`/`La`/`L'`), d'accent, de casse ou de tiret, et signalement des séries ayant plusieurs livres sur le même numéro de tome (`series_index`).
- **Fusion canonique des séries** : regroupement automatique en `O(N)` des séries scindées par une variante d'article initial (`Le`/`La`/`L'`), d'accent, de casse ou de tiret.
- **Restauration des dates de publication** : extraction de l'année réelle depuis l'en-tête `.opf`, les pages de copyright/colophon des EPUB, le résumé (`comments`) ou l'année entre parenthèses dans le titre (`(YYYY)`), ainsi que le nettoyage des extensions de fichiers dans les identifiants ISBN.
- **Correction automatique des langues** : détection hybride (texte interne EPUB + titre) pour basculer en français (`fra`) les livres mal étiquetés en anglais (`eng`).
- **Détection des scans OCR cassés** : analyse rapide du texte interne des EPUB (avec décodage des entités HTML) pour signaler les numérisations illisibles.
- **Normalisation de la casse & détection d'intrus** : correction des noms en majuscules (`Prénom NOM` → `Prénom Nom`) et signalement des fichiers système, administratifs, pages Wikipédia ou notices de couverture.
- **Déduplication d'auteurs** : fusion canonique des variantes d'accents, casse, inversions `Nom, Prénom` et initiales (`Prénom Nom` ↔ `Prénom Initiale. Nom`).
- **Titres, auteurs & doublons** : sauvegarde automatique préalable de `metadata.db`,
  nettoyage des métadonnées et fusion des formats.
- **Séries & tags** : détection dynamique des séries et unification des étiquettes.
- **Liseuse Kobo** : sauvegarde de `KoboReader.sqlite` et restauration des statuts
  de lecture.

## Installation
1. Ouvrir Calibre > *Préférences > Extensions > Charger une extension à partir d'un fichier*.
2. Sélectionner `Nettoyeur_9000.zip` puis redémarrer Calibre.

## Licence
Sources du plugin sous licence **MIT** (voir `LICENSE`). L'ensemble combiné
chargé dans Calibre relève de la **GNU GPL v3**.

## Crédits
Conçu et développé par **xma** avec l'assistance de **Gemini** (Google).
