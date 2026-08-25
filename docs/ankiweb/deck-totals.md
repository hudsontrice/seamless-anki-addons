# Deck Totals — Seamless Anki

Add a **Total** column to Anki's deck list that agrees with Browse.

## Why this is different

Anki's deck list tells you what is due, but it does not show the full size of
each deck. Basic total-count add-ons can also make cards appear to vanish from
their home deck while a filtered deck is using them.

Deck Totals follows Anki's deck model:

- **Regular decks** count cards whose home is that deck, including cards
  temporarily gathered into a filtered deck.
- **Parent decks** include regular subdecks.
- **Filtered decks** count the unique cards matching their saved searches, not
  only cards currently gathered.

Click a calculated total to open Browse with the same search. This can be
disabled in Config.

Counting runs in the background. If a filtered search is invalid, the add-on
shows a dash rather than a misleading physical count.

If another deck-list add-on already supplies a **Total** column, this add-on
reuses it to prevent duplicate Total columns. Disable one provider if you need
the other add-on's counting semantics.

## Configuration

- `show_total_column`: show or hide the column.
- `open_browser_on_click`: enable click-to-Browse.

## Compatibility

- Anki Desktop 26.05+
- Tested on Anki 26.05 for macOS
- Desktop UI only; no AnkiMobile or AnkiDroid add-on is needed

Designed to work with **Filtered Deck Rebuild — Seamless Anki**. Add-ons that
replace the deck-list table may conflict.

## Privacy and support

No network access, telemetry, accounts, or collection modification.

Source, documentation, and bug reports:
<https://github.com/hudsontrice/seamless-anki-addons>

Licensed under GNU AGPL-3.0-or-later.
