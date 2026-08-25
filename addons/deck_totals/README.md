# Deck Totals — Seamless Anki

Adds a **Total** column to Anki's deck list whose values match the cards you
would find in Browse.

## Behavior

- Regular decks count cards whose home is that deck, including cards currently
  borrowed by a filtered deck.
- Parent decks include cards from regular subdecks.
- Filtered decks count the unique cards matching their saved search criteria.
- Clicking a calculated total opens Browse with the same search.
- Counting runs in the background so filtered searches do not block the UI.
- If another deck-list add-on already provides a **Total** column, Deck Totals
  reuses that column to avoid showing two identically named columns.

If a filtered search cannot be evaluated, the add-on displays a dash instead
of silently substituting a different kind of count.

## Configuration

Open **Tools → Add-ons → Deck Totals — Seamless Anki → Config**.

- `show_total_column`: show or hide the column.
- `open_browser_on_click`: enable or disable click-to-Browse.

## Compatibility

- Anki Desktop 26.05 or newer
- Tested on Anki 26.05 for macOS
- No mobile add-on is required; this add-on changes only the desktop deck list.

The add-on is designed to coexist with **Filtered Deck Rebuild — Seamless
Anki**. An add-on that owns a Total column with different semantics may
conflict; disable one provider if its values should be preserved.

## Privacy and support

This add-on has no network access, telemetry, accounts, or data collection. It
reads deck/card metadata locally to calculate counts and does not modify cards.

Source and support:
<https://github.com/hudsontrice/seamless-anki-addons>

Licensed under GNU AGPL-3.0-or-later.
