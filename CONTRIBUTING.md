# Contributing

## Layout

- `data/id/` Indonesian datasets, one JSON file per category
- `data/en/` English datasets, one JSON file per category
- `index.json` category index with counts and file paths
- `schema/item.schema.json` item format
- `tools/validate.py` dataset validator
- `vectors/` embedding index, one vector per item
- `tools/dedupe.py` anti-duplicate checker for new items
- `docs/CATEGORIES.md` category scopes and naming rules
- `docs/DEDUPE.md` how to add items without redundancy
- `CHANGELOG.md` release history

## Rules

- Languages are Indonesian (`id`) and English (`en`) for now.
- Every item exists in both languages with the same `id` and `no`.
- `no` is permanent per category and is never reused.
- Keep facts accurate and timeless. Frame changing records with a year.
- Images must be free to reuse. Record `image_url`, `image_source`,
  `image_license`, and attribution when the license requires it.
- Every item has a unique `concept` key, the same in both languages.
- Follow the category scope rules in `docs/CATEGORIES.md`. In
  particular, math-quiz items need reasoning; bare arithmetic drills
  that an app could generate randomly do not belong in the dataset.
- Before adding items, check candidates with `tools/dedupe.py check`,
  then rebuild the index with `tools/dedupe.py build`.
- Run `python3 tools/validate.py` before opening a pull request.
- Bump the version in `index.json` and every data file, and add a
  `CHANGELOG.md` entry, in the same change: major for incompatible
  structure changes, minor for added items or fields, patch for fixes.
