# Changelog

## 1.1.0 - 2026-12-17

+ Every answer-bearing item now includes a hint and explanation in
  Indonesian and English
+ Rewrote formulaic guess hints and explanations, repaired factual
  and duplicate items found by independent audit, and recorded
  jurisdiction-specific poster license bases
+ Cinema categories grow from 100 to 150 items per language each,
  with structured medium, era, and year metadata and derived tags
+ Added Dexter: Resurrection and Dune: Part Two as distinct modern
  cinema items without duplicating Dune (2021)
+ Added trivia-physics and trivia-biology with 300 items per
  language each
+ Dataset grows to 11,350 items per language in 45 categories
+ Schema and validator enforce answer support, fact and poll shape,
  cinema metadata, derived cinema tags, hint answer leakage, and
  film repetition across clue modes
+ Rebuilt duplicate-check vectors for the new items and indexed tag
  changes

## 1.0.0 - 2026-12-15

+ Initial release: 10,500 items per language in Indonesian and
  English, 43 categories grouped as guess, trivia, and play
+ Paired items with stable ids, numbering, and unique concept keys
+ Item schema, category index, and validation tool
+ Cinema guess categories: movie, movie synopsis, movie poster
  with public-domain posters, actor, and series
+ Layered duplicate check in `tools/dedupe.py` with concept keys,
  lexical similarity, and a two-model embedding ensemble indexed
  for both languages in `vectors/`
+ Category scope rules in `docs/CATEGORIES.md`
