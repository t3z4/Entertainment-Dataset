# Categories

Every category belongs to one group in `index.json`: `guess`,
`trivia`, or `play`. Category slugs use one naming pattern:
`guess-<entity>` for identification games, `trivia-<topic>` for
knowledge questions, and a plain format name for play categories
such as `riddles` or `absurd`.

## Answer support

Every answer-bearing item has a nonempty `hint` and `explanation` in
both languages. The hint is one specific clue that helps without
containing the answer or an alias as a phrase, repeating the prompt
or choices, or using a generic template. The explanation adds useful
context after answering instead of merely restating the prompt.

`fact` items state a fact, carry an explanation, and have no answer,
aliases, hint, or choices. `poll` items have exactly two choices and
no answer, aliases, hint, or explanation.

## Scope rules

- Guess categories identify one entity from a clue, image, emoji, or
  phrase. The clue must not contain the answer or its aliases.
- Trivia categories ask a question about a topic. A trivia item must
  not reuse the clue of a guess item for the same entity, and must
  not repeat a question that belongs to a more specific category.
- `trivia-culture` covers arts, language, customs, and everyday
  life. Topics with their own category (science, geography, sports,
  movies, music, books, food, and so on) belong there instead.
- `trivia-science` is general science: broad concepts, chemistry,
  Earth science, and cross-disciplinary questions that do not need a
  deep physics or biology treatment.
- `trivia-physics` is the deep physics category. It mixes theory
  with reasoning calculations across mechanics, including uniform
  and uniformly accelerated motion, dynamics, energy, momentum,
  rotation, fluids, temperature and heat, thermodynamics, waves and
  optics, electricity and magnetism, modern physics, and medical
  physics. Calculation hints give a strategy without the final
  result, and explanations show the relation, substitution or
  reasoning, and unit. Bare arithmetic drills do not belong here.
- `trivia-biology` is the deep biology category: cell and molecular
  biology, genetics, evolution, microbiology, plants, animals,
  human physiology, ecology, biotechnology, and health. Items
  should test a mechanism, structure, process, or classification
  distinction. General animal identification belongs in
  `trivia-animals`, habitats and environmental facts in
  `trivia-nature`, and everyday body facts in `trivia-body`; deep
  physiology and mechanism questions belong in `trivia-biology`.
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

## Cinema taxonomy

Cinema categories stay organized by clue mode instead of splitting
into many medium and era categories:

- `guess-movie` uses an emoji sequence with year and genre.
- `guess-movie-synopsis` uses a plot synopsis without character
  names.
- `guess-movie-poster` uses a poster image with a recorded free
  license or public-domain basis.
- `guess-actor` uses famous roles.
- `guess-series` uses a series premise.

A film does not repeat across the movie, synopsis, and poster modes.
Sequels count as distinct films only when the title, concept, answer,
and aliases are unambiguous. Poster images may show the film title
as printed artwork; applications that want a harder game can crop or
blur the title area. A poster is included only when its source page
supports the recorded license or public-domain basis, with source,
license, page, and attribution recorded where required. A basis such
as "Public domain in the United States" is jurisdiction-specific and
does not by itself promise public-domain status everywhere, so
applications must check the license and source page before reuse in
another jurisdiction. Copyrighted posters are not relabeled as free.

Every cinema item has structured metadata:

```json
"cinema": {"medium": "film", "era": "modern", "year": 2024}
```

- `medium` is `film` for the three film clue modes, `series` for
  `guess-series`, and `film`, `series`, or `both` for actors.
  `both` is reserved for actors with notable work in both media.
- `era` is `classic` for years before 2000 and `modern` for 2000
  and later.
- `year` is the release year for a film or series. For an actor, it
  is the verifiable screen-debut year, while `era` follows the main
  career period. An actor who debuted before 2000 can therefore be
  `modern` when the main career period is modern, and the reverse
  distinction is documented by the metadata rather than hidden.
- Tags always include `cinema`, the medium, and the era, so older
  applications can filter by tags while newer applications use the
  structured `cinema` object and `year` ranges.
- The answer title is never copied into `cinema` metadata.

Applications can therefore offer film or series games, classic or
modern games, and year-range filters without needing separate
category files for each combination.

## Media format

`media.kind` is `image`, `emoji`, or `text`. Image media carries
`image_url`, `image_source`, `image_license`, and attribution where
the license requires it, plus an `emoji` fallback where available.
Emoji media carries the emoji in `media.emoji`; text media carries
its string in `media.text`.
