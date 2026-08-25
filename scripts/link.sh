#!/usr/bin/env bash
# Symlink repo add-ons into Anki's addons21 folder so restarting Anki loads them.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ADDONS21="${ANKI_ADDONS21:-$HOME/Library/Application Support/Anki2/addons21}"
ADDON="${1:-}"

if [[ ! -d "$ADDONS21" ]]; then
  echo "Anki add-ons folder not found: $ADDONS21" >&2
  exit 1
fi

link_one() {
  local name="$1"
  local src="$ROOT/addons/$name"
  local dest="$ADDONS21/$name"
  if [[ ! -d "$src" ]]; then
    echo "No add-on at $src" >&2
    return 1
  fi
  if [[ -e "$dest" && ! -L "$dest" ]]; then
    echo "Refusing to replace a real folder: $dest" >&2
    return 1
  fi
  ln -sfn "$src" "$dest"
  echo "Linked $dest -> $src"
}

if [[ -n "$ADDON" ]]; then
  link_one "$ADDON"
else
  for path in "$ROOT/addons"/*; do
    [[ -d "$path" ]] || continue
    link_one "$(basename "$path")"
  done
fi
