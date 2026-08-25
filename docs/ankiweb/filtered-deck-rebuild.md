# Filtered Deck Rebuild — Seamless Anki

Rebuild filtered decks directly from Anki's deck list.

Hover or select a filtered-deck row to reveal a native-looking refresh action
beside Settings. Rebuild is also available at the top of that filtered deck's
Settings menu.

Rebuild empties the filtered deck and gathers cards again from its saved search
criteria—the same operation Anki provides inside a filtered deck. Success shows
how many cards were gathered, and failures are reported clearly.

The add-on never rebuilds automatically. A rebuild can modify many cards and
may create sync changes, so it only runs when you activate it.

## Configuration

- `show_hover_icon`: show the row action.
- `add_gear_menu_item`: show the Settings-menu action.

The controls are independent. Disable both to make the add-on inactive.

## Compatibility

- Anki Desktop 26.05+
- Tested on Anki 26.05 for macOS
- Desktop UI only; no AnkiMobile or AnkiDroid add-on is needed

Designed to work with **Deck Totals — Seamless Anki**. Add-ons that replace the
deck-list settings column may conflict.

## Privacy and support

No network access, telemetry, accounts, or data collection.

Source, documentation, and bug reports:
<https://github.com/hudsontrice/seamless-anki-addons>

Licensed under GNU AGPL-3.0-or-later.
