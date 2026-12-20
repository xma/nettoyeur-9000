#!/usr/bin/env bash
set -euo pipefail
rm -f Nettoyeur_9000.zip
zip -qr Nettoyeur_9000.zip __init__.py rules.py dedup.py ui.py LICENSE README.md
echo "Archive générée : $(pwd)/Nettoyeur_9000.zip"
