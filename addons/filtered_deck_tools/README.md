# Filtered Deck Rebuild — Seamless Anki

Adds a native-looking Rebuild action beside Settings on filtered-deck rows.

## Behavior

- Hover or select a filtered deck to reveal the Rebuild icon.
- Rebuild is also available at the top of that deck's Settings menu.
- When filtered decks exist, every row reserves the same action slot so
  Settings gears remain aligned; only filtered rows receive a Rebuild action.
- Success shows the number of cards gathered; failures are reported instead of
  being silently ignored.

Rebuild empties the filtered deck and gathers cards again from its saved search
criteria. It may modify many cards and create sync changes. The add-on never
rebuilds automatically.

## Configuration

Open **Tools → Add-ons → Filtered Deck Rebuild — Seamless Anki → Config**.

- `show_hover_icon`: show the row action.
- `add_gear_menu_item`: add Rebuild to the Settings menu.

The controls are independent. Disabling both makes the add-on inactive.

## Compatibility

- Anki Desktop 26.05 or newer
- Tested on Anki 26.05 for macOS
- No mobile add-on is required; this add-on changes only the desktop deck list.

The add-on is designed to coexist with **Deck Totals — Seamless Anki**. Other
add-ons that replace the deck-list settings column may conflict.

## Privacy and support

This add-on has no network access, telemetry, accounts, or data collection.

Source and support:
<https://github.com/hudsontrice/seamless-anki-addons>

Licensed under GNU AGPL-3.0-or-later.
