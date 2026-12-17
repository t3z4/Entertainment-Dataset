#!/usr/bin/env python3
"""Anti-duplicate tool for adding items to the Entertainment Dataset.

Layered ensemble, cheapest first. No single signal decides alone:
1. concept key: exact match on the canonical concept of an item.
2. normalized text: exact match on prompt, answer, and aliases.
3. lexical similarity: content-token Jaccard and character-trigram
   Jaccard against candidates found through a token inverted index.
4. semantic ensemble: two embedding models, a 512-dim English
   retrieval model and a 256-dim multilingual model indexed for both
   Indonesian and English, so paraphrases in either language match.
5. answer and concept-token overlap as supporting signals.

Signals are fused into one score. High scores reject, a wide middle
band goes to review and must be judged by a human or an AI reviewer
before the item is added; nothing in the review band is auto-accepted.
Candidates in one batch are also checked against each other.

Usage:
  python3 tools/dedupe.py build            # rebuild vectors/ indexes
  python3 tools/dedupe.py check cand.json  # check candidate item(s)
  python3 tools/dedupe.py nearest "text"   # closest existing items
  python3 tools/dedupe.py audit            # closest pairs in dataset
  python3 tools/dedupe.py benchmark        # paraphrase recall test

Candidate format: one item object or a list of them, English fields:
  {"category": "fun-facts", "concept": "fact:...", "prompt": "...",
   "answer": "...", "aliases": ["..."], "tags": ["..."]}
concept is optional; a suggestion is printed when it is missing.
An optional "id" object with Indonesian prompt/answer enables the
Indonesian side of the multilingual check.

Vector commands need: pip install -r tools/requirements-vectors.txt
Exact checks in `check` still run without it, with a warning.
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys
import unicodedata
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
PRIMARY_MODEL = "minishlab/potion-retrieval-32M"
MULTI_MODEL = "minishlab/potion-multilingual-128M"
# Fused-score verdicts. The review band is deliberately wide: at large
# scale, borderline items are cheap to review and expensive to miss.
REJECT_AT = 0.78
REVIEW_AT = 0.55
# Categories whose items share a template by design. Exact concept and
# text checks still apply; similarity alone never rejects them.
TEMPLATE_CATEGORIES = {
    "math-quiz", "logic-puzzles", "word-games", "would-you-rather",
    "guess-currency", "guess-language", "guess-element", "guess-emoji",
    "guess-flag", "guess-movie-poster",
}
SHARED_ANSWER_CATEGORIES = {"guess-currency", "guess-language", "guess-element"}

STOP = set(
    "a an the is are was were be been being what which who whom whose when "
    "where why how do does did can could has have had of in on at to for "
    "with by from as and or but if then than that this these those it its "
    "you your i we they he she them his her their our my me him us "
    "yang di ke dari dan atau ini itu adalah dengan untuk pada tidak "
    "sebuah seorang apa siapa kapan dimana mengapa bagaimana".split()
)


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def content_words(text, limit=6):
    words = [w for w in slug(text).split("-") if w and w not in STOP]
    return "-".join(words[:limit])


def tokens(text):
    return {w for w in slug(text).split("-") if w and w not in STOP and len(w) > 1}


def trigrams(text):
    s = re.sub(r"\s+", " ", norm(text))
    return {s[i:i + 3] for i in range(len(s) - 2)} if len(s) > 2 else set()


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def suggest_concept(item):
    """Deterministic canonical concept key for an English item."""
    cat = item.get("category", "item")
    prompt = item.get("prompt", "")
    answer = item.get("answer", "")
    media = item.get("media") or {}
    if cat == "guess-flag" and media.get("code"):
        return f"country:{media['code']}"
    if cat == "guess-capital":
        m = re.search(r"capital(?: city)? of (.+?)\?", prompt)
        return f"capital:{slug(m.group(1)) if m else slug(answer)}"
    guess_prefix = {
        "guess-food": "food", "guess-animal": "animal", "guess-emoji": "emoji",
        "riddles": "riddle", "guess-movie": "movie",
        "guess-movie-synopsis": "movie-synopsis",
        "guess-movie-poster": "movie-poster", "guess-actor": "actor",
        "guess-series": "series",
    }
    if cat in guess_prefix:
        return f"{guess_prefix[cat]}:{slug(answer)}"
    prefix = {"fun-facts": "fact", "true-or-false": "statement"}.get(
        cat, cat.removeprefix("trivia-"))
    base = content_words(prompt)
    ans = slug(answer)
    if ans and ans not in base.split("-"):
        base = f"{base}-{ans}" if base else ans
    return f"{prefix}:{base}"


def canonical_text(item):
    """Text that gets embedded, per locale side of an item."""
    cat = item.get("category", "")
    prompt = item.get("prompt", "")
    answer = item.get("answer", "")
    tags = " ".join(item.get("tags") or [])
    if cat == "guess-flag":
        return f"flag of the country {answer}"
    if cat == "guess-currency":
        m = re.search(r"currency of (.+?)\?", prompt)
        return f"currency of {m.group(1) if m else ''} is {answer}"
    if cat == "guess-language":
        return f"language {answer} {prompt}"
    if cat == "guess-element":
        return f"chemical element {answer} {prompt}"
    if cat == "guess-capital":
        m = re.search(r"capital(?: city)? of (.+?)\?", prompt)
        return f"capital of {m.group(1) if m else ''} is {answer}"
    if cat == "guess-movie-poster":
        return f"movie poster of the film {answer} {tags}"
    if cat.startswith("guess-") or cat == "riddles":
        return f"{answer}. {answer}. {prompt} {tags}"
    return f"{prompt} Answer: {answer}. {tags}".strip()


def load_items(locale="en"):
    index = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
    items = []
    for cat in index["categories"]:
        data = json.loads((ROOT / cat["files"][locale]).read_text(encoding="utf-8"))
        items.extend(data["items"])
    return items


def norm(text):
    # Keep non-Latin scripts: guess-language prompts differ only there.
    text = unicodedata.normalize("NFKD", text or "")
    return re.sub(r"[^\w]+", " ", text.lower(), flags=re.UNICODE).strip()


def text_hashes(item):
    """Prompt hashes are global; answer hashes are per category, because
    the same answer in another category is a different item."""
    out = {}
    generic = re.match(
        r"(guess the (movie|food|animal|job|phrase|activity|film|actor|series)"
        r"|which number is not a multiple of [0-9]+"
        r"|which country or territory has this flag"
        r"|which film does this poster show"
        r"|negara atau wilayah apa yang memiliki bendera ini"
        r"|film apa yang ditunjukkan poster ini"
        r"|angka mana yang bukan kelipatan [0-9]+"
        r"|tebak (judul film|hewan|makanan|pekerjaan|profesi|frasa|"
        r"aktivitas|kegiatan|ungkapan|film|aktor|series))",
        norm(item.get("prompt", "")))
    if norm(item.get("prompt", "")) and not generic:
        out[hashlib.sha256(norm(item["prompt"]).encode()).hexdigest()[:16]] = "prompt"
    shared = SHARED_ANSWER_CATEGORIES
    answers = ([item.get("answer", "")] + (item.get("aliases") or [])
               if (item.get("category", "").startswith("guess-")
                   and item.get("category") not in shared)
               or item.get("category") == "riddles" else [])
    for v in answers:
        if norm(v):
            key = f"{item.get('category', '')}:{norm(v)}"
            out[hashlib.sha256(key.encode()).hexdigest()[:16]] = "answer"
    return out


_MODELS = {}


def embed(texts, model_name):
    try:
        from model2vec import StaticModel
    except ImportError:
        return None
    if model_name not in _MODELS:
        _MODELS[model_name] = StaticModel.from_pretrained(model_name)
    return _MODELS[model_name].encode(texts)


def normalize_rows(vecs):
    import numpy as np

    vecs = np.asarray(vecs, dtype="float32")
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vecs / norms


def quantize(vecs):
    import numpy as np

    return np.clip(np.round(normalize_rows(vecs) * 127), -127, 127).astype("int8")


def cmd_build(_args):
    items_en = load_items("en")
    items_id = load_items("id")
    texts_en = [canonical_text(it) for it in items_en]
    texts_id = [canonical_text(it) for it in items_id]
    primary = embed(texts_en, PRIMARY_MODEL)
    multi_en = embed(texts_en, MULTI_MODEL)
    multi_id = embed(texts_id, MULTI_MODEL)
    if primary is None or multi_en is None or multi_id is None:
        print("model2vec is not installed. Run: pip install -r tools/requirements-vectors.txt")
        return 1
    out = ROOT / "vectors"
    out.mkdir(exist_ok=True)
    files = {}
    for name, vecs in (("embeddings.int8.bin", primary),
                       ("embeddings.multilingual.int8.bin", multi_en),
                       ("embeddings.multilingual.id.int8.bin", multi_id)):
        q = quantize(vecs)
        q.tofile(out / name)
        files[name] = {"dim": int(q.shape[1]), "bytes": int(q.nbytes)}
        print(f"{name}: {q.shape[0]} items, dim {q.shape[1]}, {q.nbytes} bytes")
    manifest = {
        "format_version": 2,
        "models": {"primary": PRIMARY_MODEL, "multilingual": MULTI_MODEL},
        "quantization": "int8, value = round(normalized * 127)",
        "count": len(items_en),
        "files": files,
        "ids": [it["id"] for it in items_en],
        "concepts": [it.get("concept", "") for it in items_en],
        "categories": [it["category"] for it in items_en],
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"built vectors/: {len(items_en)} items, 3 indexes")
    return 0


def load_index():
    import numpy as np

    manifest = json.loads((ROOT / "vectors" / "manifest.json").read_text(encoding="utf-8"))
    indexes = {}
    for name, meta in manifest["files"].items():
        raw = np.fromfile(ROOT / "vectors" / name, dtype="int8")
        vecs = raw.reshape(manifest["count"], meta["dim"]).astype("float32") / 127.0
        indexes[name] = normalize_rows(vecs)
    return manifest, indexes


def top_scores(vecs, query_vec, top=20):
    scores = vecs @ query_vec
    if top >= len(scores):
        order = scores.argsort()[::-1]
    else:
        order = scores.argpartition(-top)[-top:]
        order = order[scores[order].argsort()[::-1]]
    return {int(i): float(scores[i]) for i in order}


class Checker:
    """Ensemble duplicate checker over the built indexes."""

    def __init__(self):
        self.items = load_items("en")
        self.manifest, self.indexes = load_index()
        self.canonical = [canonical_text(it) for it in self.items]
        self.token_sets = [tokens(t) for t in self.canonical]
        self.trigram_sets = [trigrams(t) for t in self.canonical]
        self.inverted = defaultdict(list)
        for i, ts in enumerate(self.token_sets):
            for t in ts:
                self.inverted[t].append(i)

    def lexical_candidates(self, text, limit=50):
        counts = defaultdict(int)
        for t in tokens(text):
            for i in self.inverted.get(t, ()):  # token blocking, scales
                counts[i] += 1
        return [i for i, _ in sorted(counts.items(), key=lambda kv: -kv[1])[:limit]]

    def score_candidate(self, cand):
        """Return (fused, signals, item) rows, best first."""
        text = canonical_text(cand)
        cand_tokens = tokens(text)
        cand_trigrams = trigrams(text)
        cand_concept_tokens = tokens((cand.get("concept") or "").replace(":", " "))
        rows = {}

        def row(i):
            return rows.setdefault(i, {"primary": 0.0, "multi": 0.0})

        primary_q = embed([text], PRIMARY_MODEL)
        multi_q = embed([text], MULTI_MODEL)
        if primary_q is not None:
            for i, s in top_scores(self.indexes["embeddings.int8.bin"],
                                   normalize_rows(primary_q)[0]).items():
                row(i)["primary"] = s
        if multi_q is not None:
            q = normalize_rows(multi_q)[0]
            for name in ("embeddings.multilingual.int8.bin",
                         "embeddings.multilingual.id.int8.bin"):
                for i, s in top_scores(self.indexes[name], q).items():
                    row(i)["multi"] = max(row(i)["multi"], s)
            id_side = cand.get("id") or {}
            if id_side.get("prompt"):
                id_text = canonical_text({**cand, **id_side})
                id_q = embed([id_text], MULTI_MODEL)
                if id_q is not None:
                    q = normalize_rows(id_q)[0]
                    for name in ("embeddings.multilingual.int8.bin",
                                 "embeddings.multilingual.id.int8.bin"):
                        for i, s in top_scores(self.indexes[name], q).items():
                            row(i)["multi"] = max(row(i)["multi"], s)
        for i in self.lexical_candidates(text):
            row(i)
        scored = []
        cand_answer = norm(cand.get("answer", ""))
        for i, sig in rows.items():
            item = self.items[i]
            sig = dict(sig)
            sig["token"] = jaccard(cand_tokens, self.token_sets[i])
            sig["trigram"] = jaccard(cand_trigrams, self.trigram_sets[i])
            sig["concept"] = jaccard(
                cand_concept_tokens,
                tokens((item.get("concept") or "").replace(":", " ")))
            sig["answer"] = 1.0 if cand_answer and cand_answer == norm(
                item.get("answer", "")) else 0.0
            fused = (0.42 * max(sig["primary"], 0.0)
                     + 0.30 * max(sig["multi"], 0.0)
                     + 0.16 * sig["token"]
                     + 0.07 * sig["trigram"]
                     + 0.05 * sig["concept"])
            if sig["answer"] and cand.get("category") not in SHARED_ANSWER_CATEGORIES:
                fused += 0.06
            # Different numbers usually mean a different templated item.
            cand_nums = set(re.findall(r"\d+", cand.get("prompt", "")))
            item_nums = set(re.findall(r"\d+", item.get("prompt", "")))
            if cand_nums and item_nums and cand_nums != item_nums:
                fused -= 0.08
            scored.append((fused, sig, item))
        return sorted(scored, key=lambda r: -r[0])

    def verdict(self, cand, scored):
        if not scored or cand.get("category") in TEMPLATE_CATEGORIES:
            return "accept"
        fused, sig, _item = scored[0]
        if fused >= REJECT_AT or sig["primary"] >= 0.92 or sig["multi"] >= 0.90:
            return "reject"
        if (fused >= REVIEW_AT or sig["primary"] >= 0.75
                or sig["multi"] >= 0.72 or sig["token"] >= 0.65):
            return "review"
        return "accept"


def cmd_nearest(args):
    checker = Checker()
    cand = {"category": "", "prompt": args.text, "answer": "", "tags": []}
    scored = checker.score_candidate(cand)
    if not scored:
        print("model2vec is not installed. Run: pip install -r tools/requirements-vectors.txt")
        return 1
    for fused, sig, item in scored[:args.top]:
        print(f"{fused:.3f}  {item['id']}  {item.get('concept', '')}  "
              f"({item['category']})  primary={sig['primary']:.3f} "
              f"multi={sig['multi']:.3f} token={sig['token']:.3f}")
    return 0


def cmd_check(args):
    items = load_items("en")
    by_concept = {it.get("concept"): it for it in items if it.get("concept")}
    hash_owner = {}
    for it in items:
        for h in text_hashes(it):
            hash_owner.setdefault(h, it["id"])
    raw = json.loads(pathlib.Path(args.candidate).read_text(encoding="utf-8"))
    candidates = raw if isinstance(raw, list) else [raw]
    checker = Checker()
    seen_concepts = {}
    seen_hashes = {}
    worst = 0
    for cand in candidates:
        concept = cand.get("concept") or suggest_concept(cand)
        cand = {**cand, "concept": concept}
        print(f"candidate concept: {concept}")
        verdict = "accept"
        if concept in by_concept:
            print(f"  REJECT concept already exists: {by_concept[concept]['id']}")
            verdict = "reject"
        if concept in seen_concepts:
            print("  REJECT concept duplicated inside this batch")
            verdict = "reject"
        for h in text_hashes(cand):
            if h in hash_owner:
                print(f"  REJECT exact text match with {hash_owner[h]}")
                verdict = "reject"
            if h in seen_hashes:
                print("  REJECT exact text duplicated inside this batch")
                verdict = "reject"
        seen_concepts[concept] = cand
        for h in text_hashes(cand):
            seen_hashes[h] = cand
        scored = checker.score_candidate(cand)
        if not scored:
            print("  warning: vector check skipped, model2vec is not installed")
        else:
            for fused, sig, item in scored[:3]:
                print(f"  nearest {fused:.3f}  {item['id']}  "
                      f"{item.get('concept', '')}  ({item['category']})  "
                      f"primary={sig['primary']:.3f} multi={sig['multi']:.3f} "
                      f"token={sig['token']:.3f} trigram={sig['trigram']:.3f}")
            ensemble = checker.verdict(cand, scored)
            if ensemble == "reject":
                verdict = "reject"
            elif ensemble == "review" and verdict == "accept":
                verdict = "review"
        print(f"  verdict: {verdict}")
        worst = max(worst, {"accept": 0, "review": 1, "reject": 2}[verdict])
    return worst


def cmd_audit(args):
    """Chunked closest-pair audit; memory stays flat at any scale."""
    import numpy as np

    manifest, indexes = load_index()
    primary = indexes["embeddings.int8.bin"] * (0.42 ** 0.5)
    multi = indexes["embeddings.multilingual.int8.bin"] * (0.30 ** 0.5)
    combined = np.hstack([primary, multi])
    pairs = []
    chunk = 512
    for start in range(0, len(combined), chunk):
        block = combined[start:start + chunk] @ combined.T
        for offset in range(block.shape[0]):
            i = start + offset
            block[offset, i] = -1
            j = int(block[offset].argmax())
            if i < j and block[offset, j] >= args.threshold:
                pairs.append((float(block[offset, j]), manifest["ids"][i],
                              manifest["concepts"][i], manifest["ids"][j],
                              manifest["concepts"][j]))
    for score, a, ca, b, cb in sorted(pairs, reverse=True):
        print(f"{score:.3f}  {a} {ca}  ~  {b} {cb}")
    print(f"{len(pairs)} pairs at or above {args.threshold}")
    return 0


def cmd_benchmark(_args):
    """Paraphrase duplicates must not accept; hard negatives must accept."""
    path = ROOT / "tools" / "dedupe_benchmark.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    checker = Checker()
    dup_total = dup_caught = neg_total = neg_clean = 0
    for case in cases:
        cand = case["candidate"]
        scored = checker.score_candidate(cand)
        verdict = checker.verdict(cand, scored)
        fused = scored[0][0] if scored else 0.0
        nearest_id = scored[0][2]["id"] if scored else "-"
        if case["expect"] == "duplicate":
            dup_total += 1
            caught = verdict in ("reject", "review")
            dup_caught += caught
            mark = "ok " if caught else "MISS"
        else:
            neg_total += 1
            clean = verdict != "reject"  # review is a safe outcome
            neg_clean += clean
            mark = "ok " if clean else "FALSE"
        print(f"{mark} expect={case['expect']:<9} verdict={verdict:<7} "
              f"score={fused:.3f} nearest={nearest_id}  {case['note']}")
    print(f"duplicate recall (reject or review): {dup_caught}/{dup_total}")
    print(f"hard negatives not rejected: {neg_clean}/{neg_total}")
    return 0 if dup_caught == dup_total else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    check = sub.add_parser("check")
    check.add_argument("candidate")
    near = sub.add_parser("nearest")
    near.add_argument("text")
    near.add_argument("--top", type=int, default=5)
    audit = sub.add_parser("audit")
    audit.add_argument("--threshold", type=float, default=0.55)
    sub.add_parser("benchmark")
    args = parser.parse_args()
    return {"build": cmd_build, "check": cmd_check, "nearest": cmd_nearest,
            "audit": cmd_audit, "benchmark": cmd_benchmark}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
