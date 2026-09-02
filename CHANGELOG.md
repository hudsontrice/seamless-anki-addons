# Changelog

All notable changes to the Simply Anki add-ons are documented here.

## 1.0.0 — 2026-08-31

### Flag Labels — Simply Anki

- Add Tools → Flag Labels for naming each of Anki’s seven flags.
- Show those words to the left of the flag icon on the card screen,
  vertically centered with the icon.
- Keep Browse and Flag menus in sync with the same names.
- Default orange to `must learn` and purple to `needs correction`.

## 1.0.0 — 2026-08-25

### Deck Totals — Simply Anki

- Add Browse-aligned totals for regular, parent, and filtered decks.
- Keep home-deck cards counted while filtered decks temporarily hold them.
- Run count searches in the background and expose failures honestly.
- Add optional click-to-Browse, localized Total label, RTL layout, keyboard
  focus styles, and accessible labels.

### Filtered Deck Rebuild — Simply Anki

- Add a native-looking Rebuild action beside filtered-deck Settings.
- Add Rebuild to filtered-deck Settings menus.
- Report rebuild results and failures.
- Add localized labels, accessible controls, RTL spacing, and conditional
  options-column sizing.

### Deck Progress — Simply Anki

- Add Simulate to regular deck Settings menus.
- Forecast new-card completion and workload through a target date.
- Highlight review-limit spikes and calculate target-date pace.
- Match Anki’s stats and options layout, including a Range dropdown.

### Review Calendar — Simply Anki

- Add a GitHub-style review calendar to the deck list and overview.
- Bucket days with Anki’s day cutoff so DST matches Stats → Calendar.
- Show streak, days learned, daily average, and optional future due.
- Color upcoming due days with a separate Due theme on the same intensity scale.

### Distribution

- Adopt the Simply Anki naming family and GNU AGPL-3.0-or-later.
- Add validated flat `.ankiaddon` packaging and exclude Anki-managed files.
- Add release documentation, privacy notes, and automated tests.
