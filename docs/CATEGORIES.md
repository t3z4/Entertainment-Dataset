# Categories

Every category belongs to one group in `index.json`: `guess`,
`trivia`, or `play`. Category slugs use one naming pattern:
`guess-<entity>` for identification games, `trivia-<topic>` for
knowledge questions, and a plain format name for play categories
such as `riddles` or `absurd`.

## Scope rules

- Guess categories identify one entity from a clue, image, emoji, or
  phrase. The clue must not contain the answer or its aliases.
- Trivia categories ask a question about a topic. A trivia item must
  not reuse the clue of a guess item for the same entity, and must
  not repeat a question that belongs to a more specific category.
- `trivia-culture` covers arts, language, customs, and everyday
  life. Topics with their own category (science, geography, sports,
  movies, music, books, food, and so on) belong there instead.
- `fun-facts` states a fact; `true-or-false` asks the player to
  judge one. The same topic does not appear in both.
- `math-quiz` contains word problems and concept questions that need
  reasoning. Bare arithmetic drills are excluded because an
  application can generate them with random numbers.
- `absurd` items are silly scenarios with one defensible answer, not
  plain trivia in costume.
- `would-you-rather` items are `poll` type: exactly two choices and
  no correct answer.
- `word-games` items are valid word puzzles in each language; the
  Indonesian and English sides use the same game type.
- `logic-puzzles` covers number sequences and odd-one-out questions
  with a verified unique answer among the choices.
- Cinema guess categories each use one clue mode only:
  `guess-movie` uses an emoji sequence with year and genre,
  `guess-movie-synopsis` uses a plot synopsis without character
  names, `guess-movie-poster` uses a public-domain poster image,
  `guess-actor` uses famous roles, and `guess-series` uses a series
  premise. A film does not repeat across the movie, synopsis, and
  poster modes. Poster images may show the film title as printed
  artwork; applications that want a harder game can crop or blur
  the title area.

## Media format

`media.kind` is `image`, `emoji`, or `text`. Image media carries
`image_url`, `image_source`, `image_license`, and attribution where
the license requires it, plus an `emoji` fallback where available.
Emoji media carries the emoji in `media.emoji`; text media carries
its string in `media.text`.
