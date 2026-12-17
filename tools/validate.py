#!/usr/bin/env python3
"""Validate the Entertainment Dataset. Standard library only."""
import json
import pathlib
import re
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOCALES = ["id", "en"]
TYPES = {"guess", "multiple_choice", "fact", "true_false", "riddle", "poll"}
ANSWER_TYPES = {"guess", "multiple_choice", "true_false", "riddle"}
CINEMA_CATEGORIES = {
    "guess-movie",
    "guess-movie-synopsis",
    "guess-movie-poster",
    "guess-actor",
    "guess-series",
}
FILM_CLUE_CATEGORIES = {
    "guess-movie",
    "guess-movie-synopsis",
    "guess-movie-poster",
}
CINEMA_MEDIUM = {
    "guess-movie": {"film"},
    "guess-movie-synopsis": {"film"},
    "guess-movie-poster": {"film"},
    "guess-actor": {"film", "series", "both"},
    "guess-series": {"series"},
}
ID_RE = re.compile(r"^[A-Z]+-[0-9]{4,}$")
CONCEPT_RE = re.compile(r"^[a-z0-9-]+:.+$")
TAG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def norm(text):
    text = unicodedata.normalize("NFKD", str(text or "")).lower()
    return re.sub(r"[^\w]+", " ", text, flags=re.UNICODE).strip()


def contains_phrase(haystack, phrase):
    needle = norm(phrase)
    return bool(needle and f" {needle} " in f" {norm(haystack)} ")


def main():
    errors = []
    index = load(ROOT / "index.json")
    categories = index.get("categories") or []
    if not is_text(index.get("version")):
        errors.append("index: missing version")
    if index.get("locales") != LOCALES:
        errors.append(f"index: locales must be {LOCALES}")
    slugs = [cat.get("slug") for cat in categories]
    if len(slugs) != len(set(slugs)):
        errors.append("index: duplicate category slug")

    seen_ids = {}
    seen_concepts = {}
    film_answers = {}
    for cat in categories:
        slug = cat.get("slug")
        if cat.get("group") not in ("guess", "trivia", "play"):
            errors.append(f"{slug}: missing or invalid group")
        per_locale = {}
        for locale in LOCALES:
            path = ROOT / cat["files"][locale]
            if not path.exists():
                errors.append(f"missing file {path}")
                continue
            data = load(path)
            items = data.get("items") or []
            per_locale[locale] = items
            if data.get("locale") != locale:
                errors.append(f"{slug}/{locale}: locale field mismatch")
            if data.get("category") != slug:
                errors.append(f"{slug}/{locale}: category field mismatch")
            if data.get("version") != index.get("version"):
                errors.append(f"{slug}/{locale}: version != index version")
            if data.get("count") != len(items):
                errors.append(f"{slug}/{locale}: count field != items")
            if cat.get("counts", {}).get(locale) != len(items):
                errors.append(f"{slug}/{locale}: index count != items")

            prompts = set()
            for pos, item in enumerate(items, 1):
                where = f"{slug}/{locale} #{pos}"
                item_id = item.get("id")
                if not is_text(item_id) or not ID_RE.match(item_id):
                    errors.append(f"{where}: invalid id {item_id!r}")
                if item.get("no") != pos:
                    errors.append(f"{where}: no is {item.get('no')}, expected {pos}")
                if item.get("category") != slug:
                    errors.append(f"{where}: wrong category")
                concept = item.get("concept")
                if not is_text(concept) or not CONCEPT_RE.match(concept):
                    errors.append(f"{where}: missing or invalid concept")
                elif locale == LOCALES[0]:
                    if concept in seen_concepts:
                        errors.append(f"{where}: duplicate concept {concept}")
                    seen_concepts[concept] = item_id
                item_type = item.get("type")
                if item_type not in TYPES:
                    errors.append(f"{where}: unknown type {item_type}")
                difficulty = item.get("difficulty")
                if not isinstance(difficulty, int) or not 1 <= difficulty <= 5:
                    errors.append(f"{where}: difficulty out of range")
                tags = item.get("tags")
                if (
                    not isinstance(tags, list)
                    or not tags
                    or len(tags) != len(set(tags))
                    or any(not is_text(tag) or not TAG_RE.match(tag) for tag in tags)
                ):
                    errors.append(f"{where}: tags must be unique lowercase slugs")
                    tags = tags if isinstance(tags, list) else []
                if not is_text(item.get("prompt")):
                    errors.append(f"{where}: empty prompt")

                text_fields = ["prompt", "answer", "hint", "explanation"]
                for field in text_fields:
                    value = item.get(field)
                    if isinstance(value, str) and "\u2014" in value:
                        errors.append(f"{where}: em dash in {field}")
                for choice in item.get("choices") or []:
                    if isinstance(choice, str) and "\u2014" in choice:
                        errors.append(f"{where}: em dash in choices")

                media_sig = json.dumps(
                    item.get("media") or {}, sort_keys=True, ensure_ascii=False
                )
                # Choices are part of identity: odd-one-out items share
                # a prompt template and differ only in their choices.
                prompt_key = (
                    item.get("prompt"),
                    media_sig,
                    tuple(item.get("choices") or ()),
                )
                if prompt_key in prompts:
                    errors.append(f"{where}: duplicate prompt")
                prompts.add(prompt_key)

                if item_type == "fact":
                    if not is_text(item.get("explanation")):
                        errors.append(f"{where}: fact must have a nonempty explanation")
                    for field in ("answer", "aliases", "hint", "choices"):
                        if field in item:
                            errors.append(f"{where}: fact must not have {field}")
                elif item_type == "poll":
                    for field in ("answer", "aliases", "hint", "explanation"):
                        if field in item:
                            errors.append(f"{where}: poll must not have {field}")
                elif item_type in ANSWER_TYPES or "answer" in item:
                    if not is_text(item.get("answer")):
                        errors.append(f"{where}: answer-bearing item missing answer")
                    if not is_text(item.get("hint")):
                        errors.append(
                            f"{where}: answer-bearing item must have a nonempty hint"
                        )
                    if not is_text(item.get("explanation")):
                        errors.append(
                            f"{where}: answer-bearing item must have a nonempty explanation"
                        )
                    aliases = item.get("aliases")
                    if (
                        not isinstance(aliases, list)
                        or not aliases
                        or len(aliases) != len(set(aliases))
                        or any(not is_text(alias) for alias in aliases)
                    ):
                        errors.append(
                            f"{where}: answer-bearing item must have nonempty unique aliases"
                        )
                        aliases = aliases if isinstance(aliases, list) else []
                    for alias in aliases:
                        if is_text(alias) and alias != alias.lower():
                            errors.append(f"{where}: alias not lowercase: {alias}")
                    if is_text(item.get("hint")):
                        for value in [item.get("answer")] + aliases:
                            if is_text(value) and contains_phrase(item["hint"], value):
                                errors.append(
                                    f"{where}: hint contains answer or alias: {value}"
                                )
                                break

                choices = item.get("choices")
                if item_type in ("multiple_choice", "true_false", "poll"):
                    expected = 4 if item_type == "multiple_choice" else 2
                    if (
                        not isinstance(choices, list)
                        or len(choices) != expected
                        or len(set(choices)) != len(choices)
                        or any(not is_text(choice) for choice in choices)
                    ):
                        errors.append(
                            f"{where}: {item_type} must have {expected} unique choices"
                        )
                    elif item_type != "poll" and item.get("answer") not in choices:
                        errors.append(f"{where}: answer not in choices")
                elif choices is not None:
                    errors.append(f"{where}: {item_type} must not have choices")

                media = item.get("media") or {}
                if media:
                    kind = media.get("kind")
                    if kind not in ("image", "emoji", "audio", "text"):
                        errors.append(f"{where}: invalid media kind {kind!r}")
                    if kind == "image":
                        for field in ("image_url", "image_source", "image_license"):
                            if not is_text(media.get(field)):
                                errors.append(f"{where}: image media missing {field}")
                    if kind == "emoji" and not is_text(media.get("emoji")):
                        errors.append(f"{where}: emoji media missing emoji")
                    if kind == "text" and not is_text(media.get("text")):
                        errors.append(f"{where}: text media missing text")
                    for field in ("image_url", "image_page"):
                        value = media.get(field)
                        if value and not str(value).startswith("https://"):
                            errors.append(f"{where}: {field} must be https")

                cinema = item.get("cinema")
                if slug in CINEMA_CATEGORIES:
                    if not isinstance(cinema, dict) or set(cinema) != {
                        "medium",
                        "era",
                        "year",
                    }:
                        errors.append(
                            f"{where}: cinema item must have cinema medium, era, and year"
                        )
                    else:
                        medium = cinema.get("medium")
                        era = cinema.get("era")
                        year = cinema.get("year")
                        if medium not in CINEMA_MEDIUM[slug]:
                            errors.append(
                                f"{where}: cinema medium {medium!r} does not match category"
                            )
                        if era not in ("classic", "modern"):
                            errors.append(f"{where}: invalid cinema era {era!r}")
                        if not isinstance(year, int) or not 1800 <= year <= 2100:
                            errors.append(f"{where}: invalid cinema year {year!r}")
                        elif slug != "guess-actor":
                            expected_era = "classic" if year < 2000 else "modern"
                            if era != expected_era:
                                errors.append(
                                    f"{where}: cinema era {era} does not match year {year}"
                                )
                        expected_tags = {"cinema", medium, era}
                        if not expected_tags.issubset(set(tags)):
                            errors.append(
                                f"{where}: cinema tags must include cinema, medium, and era"
                            )
                elif cinema is not None:
                    errors.append(f"{where}: non-cinema item must not have cinema metadata")

                if slug in FILM_CLUE_CATEGORIES and is_text(item.get("answer")):
                    key = (locale, norm(item["answer"]))
                    previous = film_answers.get(key)
                    current = (slug, item_id)
                    if previous and previous != current:
                        errors.append(
                            f"{where}: film answer repeats across clue modes: "
                            f"{item['answer']} also in {previous[0]}/{previous[1]}"
                        )
                    else:
                        film_answers[key] = current

                if locale == LOCALES[0] and is_text(item_id):
                    if item_id in seen_ids:
                        errors.append(f"{where}: duplicate id {item_id}")
                    seen_ids[item_id] = slug

        if len(per_locale) == 2:
            a, b = per_locale["id"], per_locale["en"]
            if len(a) != len(b):
                errors.append(f"{slug}: id/en count mismatch")
            for x, y in zip(a, b):
                if x.get("id") != y.get("id") or x.get("no") != y.get("no"):
                    errors.append(
                        f"{slug}: id/en pairing mismatch at {x.get('id')}"
                    )
                for field in ("concept", "difficulty", "type", "tags", "cinema"):
                    if x.get(field) != y.get(field):
                        errors.append(
                            f"{slug}: id/en {field} mismatch at {x.get('id')}"
                        )

    total = sum(cat.get("counts", {}).get("id", 0) for cat in categories)
    if index.get("total_per_locale") != total:
        errors.append("index: total_per_locale does not match category counts")
    if errors:
        print("INVALID")
        for err in errors[:100]:
            print("-", err)
        if len(errors) > 100:
            print(f"- ... and {len(errors) - 100} more errors")
        return 1
    print(
        f"OK: {len(categories)} categories, {total} items per locale, "
        f"{total * 2} total"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
