# AnkiWeb release checklist

## Shared

- Build from a clean source tree.
- Run all automated tests and JavaScript syntax checks.
- Confirm each `.ankiaddon` has files at the archive root.
- Confirm no `__pycache__`, compiled Python, `meta.json`, or local state.
- Install each archive through **Tools → Add-ons → Install from file…**.
- Restart Anki and inspect the console for errors or deprecation warnings.
- Use support URL:
  `https://github.com/hudsontrice/simply-anki-addons/issues`
- Configure the AnkiWeb branch minimum as **26.05** and leave the branch open
  for newer releases; the listing must say **tested on 26.05 for macOS**.
- Use the corresponding Markdown file in this directory as listing copy.

## Deck Totals

- Verify regular, parent, empty, suspended, buried, and nested decks.
- Verify cards borrowed by a filtered deck remain in the home total.
- Verify single- and multi-search filtered decks.
- Compare every displayed total with its click-to-Browse result.
- Verify loading and invalid-search states.
- Verify click-through disabled and column disabled configurations.

Suggested tags: `decks`, `filtered decks`, `browser`, `statistics`.

## Filtered Deck Rebuild

- Verify the icon appears only for filtered decks.
- Verify Settings gears remain aligned across all rows.
- Verify success count and failure feedback.
- Verify both configuration switches independently.
- Verify dark mode, keyboard focus, RTL spacing, and a narrow window.

Suggested tags: `decks`, `filtered decks`, `workflow`, `rebuild`.

## Deck Progress

- Verify Simulate appears on regular and parent decks, not filtered decks.
- Compare 30-, 60-, 90-day, 6-month, and target-date forecasts.
- Verify mixed-preset parents, empty decks, disabled FSRS, and zero limits.
- Verify target-date pace without changing deck options.
- Verify loading, failure, dark mode, keyboard focus, RTL, and narrow layouts.

Suggested tags: `decks`, `statistics`, `forecast`, `FSRS`.

## Review Calendar

- Verify the calendar appears on the deck list and deck overview.
- Compare a few day counts with Stats → Calendar (same day_cutoff).
- Verify DST-safe behavior matches Stats after changing “Next day starts at”.
- Verify streak, click-to-Browse, week-start labels, and exclude-reschedules.
- Verify dark mode and a narrow window.

Suggested tags: `statistics`, `calendar`, `streak`, `reviews`.

## Flag Labels

- Verify Tools → Flag Labels lists all seven colors with shortcuts.
- Verify saving a word shows it to the left of the flag on the card.
- Verify clearing a word hides the label and restores Anki’s flag name.
- Verify Tools → Add-ons → Config opens the same dialog.
- Verify Browse / Flag menus pick up the saved names.
- Verify dark mode, RTL (label stays inward of the icon), and preview.

Suggested tags: `flags`, `reviewer`, `workflow`.

## Screenshots

- Deck list with both add-ons enabled in dark mode.
- Deck Totals click opening the matching Browse search.
- Filtered-deck row hovered with Settings and Rebuild aligned.
- Deck Progress dialog showing the workload chart and completion date.
- Review Calendar on the deck list with streak stats.
- Flag Labels on a flagged card, plus the Tools dialog.
- Optional light-mode screenshot for each listing.
