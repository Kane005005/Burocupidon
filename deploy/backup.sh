#!/usr/bin/env bash
# Sauvegarde de la base SQLite (copie cohérente même si le site tourne).
# Usage : bash deploy/backup.sh   — à planifier dans l'onglet "Tasks" de PythonAnywhere.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups
STAMP=$(date +%Y%m%d-%H%M%S)
python3 - "$STAMP" <<'PY'
import sqlite3, sys
src = sqlite3.connect("db.sqlite3")
dst = sqlite3.connect(f"backups/db-{sys.argv[1]}.sqlite3")
src.backup(dst); dst.close(); src.close()
PY
ls -1t backups/db-*.sqlite3 | tail -n +15 | xargs -r rm --   # garde les 14 dernières
echo "Sauvegarde : backups/db-$STAMP.sqlite3"
