# Library Cleaner

> [🇬🇧 English](#english) · [🇫🇷 Français](#francais)

<a id="english"></a>
## 🇬🇧 English

**Library Cleaner** is a fast, non-destructive Calibre plugin designed to clean up large ebook libraries, detect duplicates in linear time, fix metadata issues, and back up or restore Kobo reading progress.

### Key Features

- **Smart Title & Author Cleanup**: Removes file extensions, trailing bracketed tags, genre subtitles (`: roman`, `: thriller`), and `(YYYY)` year suffixes; normalizes `Last, First` author names, fixes uppercase/lowercase drift, and splits concatenated co-authors.
- **Smart Tag Cleanup & Canonical Deduplication**: Strips noisy metadata prefixes (`Genre :`, `Cycle :`), ISO timestamps, trailing ISBNs/ASINs, summary fragments, and duplicate author-name tags; merges accent, case, hyphen, and singular/plural tag variants (`Thriller` / `Thrillers`) in `O(N)`.
- **Canonical Publisher Merging & ISBN Validation**: Deduplicates publisher variants (`Acme Press` / `Acme Publishing`, `Publisher-A` / `Publisher A`) in `O(N)`, normalizes valid ISBN-10/13 checksums, extracts embedded ISBN-13s, and purges fake hash/internal IDs.
- **Canonical Series Merging & Conflict Detection**: Automatically merges series split by leading articles (`The`/`A`/`An`), accents, case, or hyphens, and flags series with duplicate volume numbers (`series_index`).
- **Missing Publication Date Recovery**: Restores missing (`0101`) publication dates offline from internal EPUB `.opf` headers, copyright/colophon pages, book summaries, or `(YYYY)` title suffixes, and strips file extensions from ISBN identifiers.
- **Summary Cleanup & ISBN/ASIN Recycling**: Strips messy Word/HTML stylesheets (`MsoNormal`, `<style>`), clears stub summaries (`< 15` chars), removes trailing store URLs, and recycles valid ISBN-10 / ASIN codes embedded in those URLs into `identifiers`.
- **HD Cover Upgrade & ZIP Integrity Check**: Replaces missing or low-resolution (`< 300x450 px`) covers with high-resolution cover images embedded inside the book's EPUB, and includes a dedicated progress-tracked ZIP integrity scanner for all EPUB/KEPUB files.
- **Optional Redundant MOBI/PRC Purge**: Safely removes unencrypted `.mobi` and `.prc` files (checked via PalmDOC header `rec0 + 0x0C`) only when a clean `.epub` source already exists, while strictly preserving `100 %` of Amazon `AZW`/`AZW3` files.
- **Fast Duplicate Detection**: Finds exact and fuzzy book/author duplicates in `O(N)` linear time using canonical buckets instead of slow quadratic comparisons.
- **Kobo Reading Progress Backup & Restore**: Exports and restores `PercentRead`, `ReadStatus`, and timestamps directly from/to `KoboReader.sqlite` across device resets or migrations.

### Installation

1. Download the latest `Library_Cleaner.zip` from the [Releases](https://github.com) page.
2. Open **Calibre** -> **Preferences** -> **Plugins** -> **Load plugin from file** and select `Library_Cleaner.zip`.
3. Restart Calibre (or install via CLI: `calibre-customize -a Library_Cleaner.zip`).

### Safety First

Every destructive action in Calibre or on a connected Kobo reader automatically creates a timestamped backup (`metadata.db.bak_*` / `KoboReader.sqlite.bak_*`) before writing any changes.

---

<a id="francais"></a>
## 🇫🇷 Français

Plugin Calibre d'entretien de bibliothèque : normalisation des titres/auteurs,
détection dynamique des séries, nettoyage des tags, déduplication et outils Kobo.

## Fonctionnalités
- **Nettoyage des résumés & recyclage d'ISBN/ASIN** : purge des feuilles de style Word/HTML sales (`MsoNormal`, `<style>`), suppression des faux résumés (`< 15` car.) et des URLs marchandes en fin de résumé tout en recyclant les ISBN-10 / ASIN valides qu'elles contiennent.
- **Amélioration des couvertures HD & vérification d'intégrité ZIP** : remplace les couvertures manquantes ou basse résolution (`< 300x450 px`) par l'image haute définition embarquée dans l'EPUB, et ajoute un bouton dédié (avec dialogue d'avertissement et barre de progression) pour contrôler l'intégrité ZIP de tous les EPUB/KEPUB.
- **Purge optionnelle des formats MOBI/PRC redondants** : suppression sécurisée (décochée par défaut) des fichiers `.mobi` et `.prc` non chiffrés (vérification de l'en-tête PalmDOC `rec0 + 0x0C`) uniquement lorsqu'un `.epub` source est déjà présent sur le livre, tout en préservant `100 %` des fichiers Amazon `AZW`/`AZW3`.
- **Nettoyage intelligent & déduplication des tags** : purge des étiquettes parasites (horodatages ISO, fragments de résumés > 55 car., ISBN/ASIN collés, préfixes `Genre :`/`Cycle :` et tags identiques aux noms d'auteurs) et fusion en `O(N)` des variantes d'accents, casse, tirets et singulier/pluriel (`Thriller` / `Thrillers`).
- **Fusion canonique des éditeurs & validation des ISBN** : déduplication en `O(N)` des variantes d'éditeurs (`Acme Press` / `Acme Publishing`, `Publisher-A` / `Publisher A`), normalisation et contrôle checksum modulo 10/11 des ISBN-10/13, extraction des ISBN-13 encapsulés et purge des faux ISBN (hashs/IDs internes).
- **Fusion canonique des séries & détection des conflits de tomes** : regroupement automatique en `O(N)` des séries scindées par une variante d'article initial (`The`/`A`/`An`), d'accent, de casse ou de tiret, et signalement des séries ayant plusieurs livres sur le même numéro de tome (`series_index`).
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
2. Sélectionner `Library_Cleaner.zip` puis redémarrer Calibre.

## Licence
Sources du plugin sous licence **MIT** (voir `LICENSE`). L'ensemble combiné
chargé dans Calibre relève de la **GNU GPL v3**.

## Crédits
Conçu et développé par **xma** avec l'assistance de **Gemini** (Google).
