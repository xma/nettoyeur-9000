#!/usr/bin/env bash
set -euo pipefail
rm -f Nettoyeur_9000.zip Library_Cleaner.zip
zip -qr Library_Cleaner.zip __init__.py rules.py dedup.py ui.py LICENSE README.md
echo "Archive générée : $(pwd)/Library_Cleaner.zip"
