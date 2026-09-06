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

Requires [Anki Desktop](https://apps.ankiweb.net/) 26.05 or newer. Quit Anki before copying folders; restart after any install.

### From a GitHub Release

1. Open [Releases](https://github.com/hudsontrice/simply-anki-addons/releases) and download the `.ankiaddon` file for the add-on you want.
2. In Anki: **Tools → Add-ons → Install from file…**
3. Choose the downloaded file and restart Anki.

| Add-on | Release file |
| --- | --- |
| Deck Totals | `deck-totals-simply-anki.ankiaddon` |
| Filtered Deck Rebuild | `filtered-deck-rebuild-simply-anki.ankiaddon` |
| Deck Progress | `deck-progress-simply-anki.ankiaddon` |
| Review Calendar | `review-calendar-simply-anki.ankiaddon` |
| Flag Labels | `flag-labels-simply-anki.ankiaddon` |

### From this repository (Windows, macOS, Linux)

Use this when you cloned or downloaded the source and want to try it without packaging.

1. Quit Anki.
2. Copy each add-on folder you want from `addons/` into Anki’s `addons21` directory:

   - Windows: `%APPDATA%\Anki2\addons21`
   - macOS: `~/Library/Application Support/Anki2/addons21`
   - Linux: `~/.local/share/Anki2/addons21`

   Example: copy `addons/review_calendar` to `%APPDATA%\Anki2\addons21\review_calendar`.
3. Start Anki.

Do not copy `__pycache__`, `.pyc`, or `meta.json`. If the same add-on is already installed from AnkiWeb, it may live in a numeric folder — replace that copy instead of adding a second one.

To build the `.ankiaddon` archives yourself (macOS/Linux, or Git Bash on Windows):

```bash
./scripts/package.sh review_calendar
```

Then install the file from `dist/` with **Tools → Add-ons → Install from file…**.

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
