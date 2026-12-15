#!/usr/bin/env python3
"""Validate the Entertainment Dataset. Standard library only."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOCALES = ["id", "en"]
TYPES = {"guess", "multiple_choice", "fact", "true_false", "riddle", "poll"}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def main():
    errors = []
    index = load(ROOT / "index.json")
    seen_ids = {}
    seen_concepts = {}
    for cat in index["categories"]:
        slug = cat["slug"]
        if cat.get("group") not in ("guess", "trivia", "play"):
            errors.append(f"{slug}: missing or invalid group")
        per_locale = {}
        for locale in LOCALES:
            path = ROOT / cat["files"][locale]
            if not path.exists():
                errors.append(f"missing file {path}")
                continue
            data = load(path)
            items = data["items"]
            per_locale[locale] = items
            if data.get("version") != index["version"]:
                errors.append(f"{slug}/{locale}: version != index version")
            if data["count"] != len(items):
                errors.append(f"{slug}/{locale}: count field != items")
            if cat["counts"][locale] != len(items):
                errors.append(f"{slug}/{locale}: index count != items")
            prompts = set()
            for pos, item in enumerate(items, 1):
                where = f"{slug}/{locale} #{pos}"
                if item["no"] != pos:
                    errors.append(f"{where}: no is {item['no']}, expected {pos}")
                if item["category"] != slug:
                    errors.append(f"{where}: wrong category")
                if not item.get("concept"):
                    errors.append(f"{where}: missing concept")
                elif locale == LOCALES[0]:
                    if item["concept"] in seen_concepts:
                        errors.append(f"{where}: duplicate concept {item['concept']}")
                    seen_concepts[item["concept"]] = item["id"]
                if item["type"] not in TYPES:
                    errors.append(f"{where}: unknown type {item['type']}")
                if not 1 <= item["difficulty"] <= 5:
                    errors.append(f"{where}: difficulty out of range")
                if not item.get("prompt"):
                    errors.append(f"{where}: empty prompt")
                media_sig = json.dumps(item.get("media") or {}, sort_keys=True, ensure_ascii=False)
                # Choices are part of identity: odd-one-out items share
                # a prompt template and differ only in their choices.
                prompt_key = (item["prompt"], media_sig,
                              tuple(item.get("choices") or ()))
                if prompt_key in prompts:
                    errors.append(f"{where}: duplicate prompt")
                prompts.add(prompt_key)
                if item["type"] in ("fact", "poll"):
                    if "answer" in item:
                        errors.append(f"{where}: {item['type']} must not have answer")
                else:
                    if not item.get("answer"):
                        errors.append(f"{where}: missing answer")
                if item["type"] in ("multiple_choice", "true_false", "poll"):
                    choices = item.get("choices", [])
                    if len(choices) < 2 or len(set(choices)) != len(choices):
                        errors.append(f"{where}: choices must be unique")
                    if item["type"] != "poll" and item.get("answer") not in choices:
                        errors.append(f"{where}: answer not in choices")
                    if item["type"] == "poll" and len(choices) != 2:
                        errors.append(f"{where}: poll must have exactly 2 choices")
                for alias in item.get("aliases", []):
                    if alias != alias.lower():
                        errors.append(f"{where}: alias not lowercase: {alias}")
                media = item.get("media") or {}
                if media.get("image_url") and not media["image_url"].startswith("https://"):
                    errors.append(f"{where}: image_url must be https")
                if media.get("image_url") and not media.get("image_license"):
                    errors.append(f"{where}: image without license")
                key = item["id"]
                if locale == LOCALES[0]:
                    if key in seen_ids:
                        errors.append(f"{where}: duplicate id {key}")
                    seen_ids[key] = slug
        if len(per_locale) == 2:
            a, b = per_locale["id"], per_locale["en"]
            if len(a) != len(b):
                errors.append(f"{slug}: id/en count mismatch")
            for x, y in zip(a, b):
                if x["id"] != y["id"] or x["no"] != y["no"]:
                    errors.append(f"{slug}: id/en pairing mismatch at {x['id']}")
                if x.get("concept") != y.get("concept"):
                    errors.append(f"{slug}: id/en concept mismatch at {x['id']}")
                if x["difficulty"] != y["difficulty"] or x["type"] != y["type"]:
                    errors.append(f"{slug}: id/en metadata mismatch at {x['id']}")
    if errors:
        print("INVALID")
        for err in errors[:100]:
            print("-", err)
        return 1
    total = sum(c["counts"]["id"] for c in index["categories"])
    print(f"OK: {len(index['categories'])} categories, {total} items per locale, {total * 2} total")
    return 0


if __name__ == "__main__":
    sys.exit(main())
