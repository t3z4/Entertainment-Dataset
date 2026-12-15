# Changelog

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
