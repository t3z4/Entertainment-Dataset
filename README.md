# Entertainment Dataset

JSON datasets for trivia and guessing games. This repository contains
data only; game logic belongs to the application using it.

Current version: 1.1.0. Languages: Indonesian (`id`) and English
(`en`), 11,350 items per language with the same numbering in both.

## Contents

- `data/id/` and `data/en/`: 45 category files per language
- `index.json`: category list with groups, item counts, and version
- `schema/item.schema.json`: item structure
- `vectors/`: embedding index used to check new items for duplicates
- `tools/validate.py`: dataset validation
- `tools/dedupe.py`: duplicate check for candidate items
- `docs/CATEGORIES.md`: category scopes and naming rules
- `docs/DEDUPE.md`: how the duplicate check works

Categories by group:

- Guess: guess-flag (234), guess-food (300), guess-animal (300),
  guess-emoji (300), guess-capital (200), guess-currency (150),
  guess-element (236), guess-landmark (150), guess-character (200),
  guess-movie (150), guess-movie-synopsis (150),
  guess-movie-poster (150), guess-actor (150), guess-series (150),
  guess-profession (150), guess-instrument (100), guess-language (150)
- Trivia: trivia-culture (300), trivia-science (300),
  trivia-physics (300), trivia-biology (300),
  trivia-history (300), trivia-geography (300), trivia-indonesia
  (300), trivia-sports (300), trivia-anime (300), trivia-games (300),
  trivia-movies (200), trivia-music (200), trivia-books (150),
  trivia-technology (200), trivia-space (150), trivia-animals (300),
  trivia-food (200), trivia-nature (200), trivia-body (200),
  trivia-transport (150)
- Play: fun-facts (400), riddles (300), true-or-false (300),
  math-quiz (300), absurd (650), would-you-rather (330),
  word-games (500), logic-puzzles (400)

## Features

- Paired Indonesian and English items with stable ids and numbering
- A unique `concept` key per item, shared across languages
- Every answer-bearing item includes a hint and explanation
- Choices, aliases, tags, and difficulty levels
- Cinema items include structured `cinema` metadata with `medium`
  (`film`, `series`, or `both` for actors), `era` (`classic` before
  2000, `modern` from 2000), and `year`; derived tags repeat the
  medium and era for tag-based filtering
- Item types: `guess`, `multiple_choice`, `fact`, `true_false`,
  `riddle`, and `poll` (two choices, no correct answer)
- Image links with license and attribution metadata where available
- A layered duplicate check combining concept keys, exact text
  matching, lexical similarity, and an ensemble of two embedding
  models indexed for both languages; borderline items go to review
  instead of being auto-accepted. It makes duplicates unlikely, it
  does not guarantee that none exist

## Versioning

The dataset follows Semantic Versioning. The current version is in
`index.json`, changes are listed in `CHANGELOG.md`, and releases are
tagged `vMAJOR.MINOR.PATCH`. Major versions change the item structure
in incompatible ways, minor versions add items or fields, and patch
versions fix existing items.

## Disclaimer

Provided as is, without warranty. Answers are checked with care, but
mistakes can happen; corrections are welcome. Images are linked, not
hosted here, and remain under their own licenses. Check
`image_license` and `image_attribution` on each item before reuse.

## License

MIT for the dataset and tools. Linked images are not covered by this
license.
