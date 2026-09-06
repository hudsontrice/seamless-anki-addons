# Simply Anki Add-ons

Small add-ons for Anki Desktop.

## Deck Totals — Simply Anki

Adds accurate total card counts to the deck list.

## Filtered Deck Rebuild — Simply Anki

Adds a Rebuild button to filtered-deck rows.

## Deck Progress — Simply Anki

Adds a compact progress and workload forecast to deck Settings.

## Review Calendar — Simply Anki

Adds a GitHub-style review calendar to the deck list and overview.

## Flag Labels — Simply Anki

Names Anki’s flags and shows the word beside the flag on the card screen.

## Compatibility

Anki Desktop 26.05+. Tested on macOS.

## Install

Requires [Anki Desktop](https://apps.ankiweb.net/) 26.05 or newer.

### Install from file

1. Download the `.ankiaddon` for the add-on you want from [`packages/`](https://github.com/hudsontrice/simply-anki-addons/tree/main/packages).
2. In Anki: **Tools → Add-ons → Install from file…**
3. Choose the downloaded file and restart Anki.

| Add-on | File |
| --- | --- |
| Deck Totals | [deck-totals-simply-anki.ankiaddon](https://github.com/hudsontrice/simply-anki-addons/raw/main/packages/deck-totals-simply-anki.ankiaddon) |
| Filtered Deck Rebuild | [filtered-deck-rebuild-simply-anki.ankiaddon](https://github.com/hudsontrice/simply-anki-addons/raw/main/packages/filtered-deck-rebuild-simply-anki.ankiaddon) |
| Deck Progress | [deck-progress-simply-anki.ankiaddon](https://github.com/hudsontrice/simply-anki-addons/raw/main/packages/deck-progress-simply-anki.ankiaddon) |
| Review Calendar | [review-calendar-simply-anki.ankiaddon](https://github.com/hudsontrice/simply-anki-addons/raw/main/packages/review-calendar-simply-anki.ankiaddon) |
| Flag Labels | [flag-labels-simply-anki.ankiaddon](https://github.com/hudsontrice/simply-anki-addons/raw/main/packages/flag-labels-simply-anki.ankiaddon) |

To rebuild an archive from source:

```bash
./scripts/package.sh review_calendar
```

That writes `dist/`. Copy the new file into `packages/` if you are publishing it.

### Copy folders from this repository

1. Download the source (**Code → Download ZIP**) or clone the repo.
2. Quit Anki.
3. Copy each add-on folder you want from `addons/` into Anki’s `addons21` directory:

   - Windows: `%APPDATA%\Anki2\addons21`
   - macOS: `~/Library/Application Support/Anki2/addons21`
   - Linux: `~/.local/share/Anki2/addons21`

   Example: copy `addons/review_calendar` to `%APPDATA%\Anki2\addons21\review_calendar`.
4. Start Anki.

Do not copy `__pycache__`, `.pyc`, or `meta.json`. If the same add-on is already installed from AnkiWeb, it may live in a numeric folder — replace that copy instead of adding a second one.

### Uninstall

**Tools → Add-ons**, select the add-on, **Delete**, then restart Anki.

## Development

```bash
python3 -m unittest discover -s tests -v
./scripts/package.sh deck_totals
./scripts/package.sh filtered_deck_tools
./scripts/package.sh deck_progress
./scripts/package.sh review_calendar
./scripts/package.sh flag_labels
```

## Support

[GitHub Issues](https://github.com/hudsontrice/simply-anki-addons/issues)

No network access or telemetry.

GNU AGPL-3.0-or-later.
