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
