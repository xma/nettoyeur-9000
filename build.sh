#!/usr/bin/env bash
set -euo pipefail
rm -f Library_Cleaner.zip plugin-import-name-library_cleaner.txt
touch plugin-import-name-library_cleaner.txt
zip -qr Library_Cleaner.zip plugin-import-name-library_cleaner.txt __init__.py rules.py dedup.py ui.py LICENSE README.md
rm -f plugin-import-name-library_cleaner.txt
echo "Archive générée : $(pwd)/Library_Cleaner.zip"
