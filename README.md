# Seamless Anki Add-ons

Small, focused Anki Desktop improvements designed to look and behave like
native features.

## Add-ons

### Deck Totals — Seamless Anki

Adds a Browse-aligned **Total** column to the deck list. Home-deck cards remain
counted while temporarily in filtered decks, and filtered rows show the cards
matching their saved searches.

See [`addons/deck_totals`](addons/deck_totals).

### Filtered Deck Rebuild — Seamless Anki

Adds a native-looking Rebuild action beside Settings on filtered-deck rows and
in their Settings menu.

See [`addons/filtered_deck_tools`](addons/filtered_deck_tools).

## Compatibility

The 1.0.0 releases target Anki Desktop 26.05 and newer and are tested on Anki
26.05 for macOS. AnkiWeb compatibility branches are authoritative; manifest
compatibility fields support direct `.ankiaddon` installation.

## Development

Link the source folders into Anki:

```bash
./scripts/link.sh deck_totals
./scripts/link.sh filtered_deck_tools
```

Fully quit and reopen Anki after Python or web-asset changes.

Run the automated checks:

```bash
python3 -m unittest discover -s tests -v
node --check addons/deck_totals/web/totals.js
node --check addons/filtered_deck_tools/web/rebuild.js
```

Build validated release archives:

```bash
./scripts/package.sh deck_totals
./scripts/package.sh filtered_deck_tools
```

Artifacts are written to `dist/`. The validator rejects wrapper directories,
compiled Python, `__pycache__`, Anki-managed `meta.json`, malformed JSON, and
missing release files.

## Privacy, security, and support

Neither add-on accesses the network, collects telemetry, requires an account,
or transmits collection data. Deck Totals is read-only. Filtered Deck Rebuild
performs Anki's standard filtered-deck rebuild only when the user activates it.

Report bugs through
[GitHub Issues](https://github.com/hudsontrice/seamless-anki-addons/issues).
See [SECURITY.md](SECURITY.md) for private security reports.

## License

GNU AGPL-3.0-or-later. See [LICENSE](LICENSE).
