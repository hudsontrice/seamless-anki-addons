#!/usr/bin/env bash
# Build and validate a flat .ankiaddon archive.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ADDON="${1:-}"
SRC="$ROOT/addons/$ADDON"
DIST="$ROOT/dist"

if [[ -z "$ADDON" ]]; then
  echo "Usage: $0 <addon-folder>" >&2
  exit 2
fi

for required in __init__.py manifest.json config.json config.md README.md; do
  if [[ ! -f "$SRC/$required" ]]; then
    echo "Missing release file: $SRC/$required" >&2
    exit 1
  fi
done

if [[ ! -f "$ROOT/LICENSE" ]]; then
  echo "Missing release license: $ROOT/LICENSE" >&2
  exit 1
fi

if [[ ! -f "$SRC/__init__.py" ]]; then
  echo "No add-on at $SRC" >&2
  exit 1
fi

mkdir -p "$DIST"
case "$ADDON" in
  deck_totals) ARTIFACT="deck-totals-simply-anki" ;;
  filtered_deck_tools) ARTIFACT="filtered-deck-rebuild-simply-anki" ;;
  deck_progress) ARTIFACT="deck-progress-simply-anki" ;;
  review_calendar) ARTIFACT="review-calendar-simply-anki" ;;
  flag_labels) ARTIFACT="flag-labels-simply-anki" ;;
  *) ARTIFACT="${ADDON//_/-}" ;;
esac
OUT="$DIST/${ARTIFACT}.ankiaddon"
rm -f "$OUT"

# Zip from inside the add-on folder so files land at the archive root.
(
  cd "$SRC"
  zip -r "$OUT" . \
    -x '*__pycache__*' \
    -x '*.pyc' \
    -x '*.pyo' \
    -x '.DS_Store' \
    -x 'meta.json' \
    -x 'tests/*' \
    -x 'user_files/*'
)
zip -j "$OUT" "$ROOT/LICENSE"

echo "Wrote $OUT"
python3 "$ROOT/scripts/validate_package.py" "$OUT"
