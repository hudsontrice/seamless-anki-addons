# AnkiWeb release checklist

## Shared

- Build from a clean source tree.
- Run all automated tests and JavaScript syntax checks.
- Confirm each `.ankiaddon` has files at the archive root.
- Confirm no `__pycache__`, compiled Python, `meta.json`, or local state.
- Install each archive through **Tools → Add-ons → Install from file…**.
- Restart Anki and inspect the console for errors or deprecation warnings.
- Use support URL:
  `https://github.com/hudsontrice/seamless-anki-addons/issues`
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

## Screenshots

- Deck list with both add-ons enabled in dark mode.
- Deck Totals click opening the matching Browse search.
- Filtered-deck row hovered with Settings and Rebuild aligned.
- Optional light-mode screenshot for each listing.
