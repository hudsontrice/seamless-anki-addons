# Contributing

Bug reports and focused pull requests are welcome.

## Reporting bugs

Open a GitHub issue and include:

- Add-on name and version
- Anki version and operating system
- Reproduction steps
- Expected and observed behavior
- Anki console output or traceback, if present
- Other add-ons that modify the deck list

Do not attach an Anki collection or private card content. Create a minimal test
deck when reproduction data is needed.

## Development

Use official Anki hooks and background operations. Avoid monkey-patching,
network dependencies, and direct collection writes unless the change requires
them and the risk is documented.

Before submitting a change:

```bash
python3 -m unittest discover -s tests -v
node --check addons/deck_totals/web/totals.js
node --check addons/filtered_deck_tools/web/rebuild.js
./scripts/package.sh deck_totals
./scripts/package.sh filtered_deck_tools
```

Contributions are licensed under GNU AGPL-3.0-or-later.
