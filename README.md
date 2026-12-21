# Nettoyeur 9000

Plugin Calibre d'entretien de bibliothèque : normalisation des titres/auteurs,
détection dynamique des séries, nettoyage des tags, déduplication et outils Kobo.

## Fonctionnalités
- **Restauration des dates de publication** : extraction de l'année réelle depuis l'en-tête `.opf` ou la page de copyright/colophon des EPUB lorsque la date est manquante (`0101`).
- **Correction automatique des langues** : détection hybride (texte interne EPUB + titre) pour basculer en français (`fra`) les livres mal étiquetés en anglais (`eng`).
- **Détection des scans OCR cassés** : analyse rapide du texte interne des EPUB (avec décodage des entités HTML) pour signaler les numérisations illisibles.
- **Normalisation de la casse & détection d'intrus** : correction des noms en majuscules (`Prénom NOM` → `Prénom Nom`) et signalement des fichiers système ou administratifs.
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
