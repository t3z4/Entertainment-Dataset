# Adding items without redundancy

Every item has a `concept` key, for example `country:ID`,
`food:rendang`, or `fact:octopus-three-hearts`. The concept is the
canonical identity of the item and is the same in Indonesian and
English. A new item whose concept already exists is a duplicate, no
matter how the wording changes.

Concept keys alone miss paraphrases, so the checker in
`tools/dedupe.py` layers several independent signals and fuses them
into one score. No single signal decides alone:

1. Concept key exact match.
2. Exact normalized text match on prompt, answer, and aliases.
3. Lexical similarity: content-token Jaccard and character-trigram
   Jaccard, with candidates found through a token inverted index so
   the check stays fast as the dataset grows.
4. Semantic ensemble: a 512-dimension English retrieval embedding
   model plus a 256-dimension multilingual model indexed for both
   Indonesian and English. A paraphrase in either language matches
   the existing item in either language.
5. Answer equality and concept-token overlap as supporting signals.
   Different numbers in the prompt lower the score, because templated
   items with different numbers are usually different items.

The embedded text is built from category, prompt, answer, tags, and
selected media or code fields. `hint` and `explanation` are not
indexed, so editing only those fields does not require a rebuild.
Adding items or changing prompt, answer, tags, category, or indexed
media fields does require one.

The indexes live in `vectors/` as int8-quantized embeddings, one row
per item, with `vectors/manifest.json` recording the models, files,
and the item id and concept of every row. Exact search over int8
rows stays practical into the millions of items, and the audit
command processes rows in chunks so memory stays flat at any scale.

## Verdicts

- Fused score at or above 0.78, or a very high single-model score:
  **reject** as a duplicate.
- Fused score from 0.55 to 0.78, or a moderately high single signal:
  **review**. A human or an AI judge must compare the candidate with
  the listed nearest items before it is added. Nothing in the review
  band is auto-accepted; the band is deliberately wide because at
  large scale borderline items are cheap to review and expensive to
  miss.
- Below the review band: **accept**.

Candidates submitted in one batch are also checked against each
other, so a generator cannot smuggle duplicates in through a single
large submission.

Some categories are exempt from the similarity verdict because their
templates look alike by design: math-quiz, logic-puzzles, word-games,
would-you-rather, guess-currency, guess-language, guess-element,
guess-emoji, guess-flag, and guess-movie-poster. Their concept keys
and exact text checks still apply. Shared answers are legitimate in
guess-currency, guess-language, and guess-element, where the entity
being asked about differs even when the answer is the same, for
example two eurozone countries.

No checker can guarantee zero semantic duplicates: paraphrases are
unbounded and topic boundaries are a human decision. The layered
ensemble plus the mandatory review band make a duplicate slipping
through unlikely, and `python3 tools/dedupe.py benchmark` measures
paraphrase recall and hard-negative behaviour on a fixed case set.

## Workflow for generators

1. Ask what already exists near your topic:

   ```sh
   python3 tools/dedupe.py nearest "octopus hearts"
   ```

   Treat the closest concepts as a forbidden list while generating.

2. Check every candidate before adding it:

   ```sh
   python3 tools/dedupe.py check candidate.json
   ```

   Exit code 0 means accept, 1 means review, 2 means reject.

3. Add accepted items to both `data/id/` and `data/en/` with the
   next permanent `no`, then rebuild and validate:

   ```sh
   pip install -r tools/requirements-vectors.txt
   python3 tools/dedupe.py build
   python3 tools/validate.py
   python3 tools/dedupe.py benchmark
   ```

`python3 tools/dedupe.py audit` lists the closest pairs already in
the dataset, which is a quick redundancy self-check.
