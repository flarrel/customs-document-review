from dataclasses import asdict
from collections import defaultdict
import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from .documents import Candidate, SCHEMAS
from .samples import generate

RULES = {
    "awb": r"\bawb\b",
    "packages": r"\bkoli\b",
    "weight": r"\b(?:bruto|gross weight)\b",
    "declaration": r"\b(?:pemberitahuan|deklarasi)\b",
    "goods": r"\b(?:uraian|deskripsi)\b",
    "hs": r"\bhs\b",
    "flight": r"\bpenerbangan\b",
}


def feature(key: str, value: str) -> str:
    shape = re.sub(r"[A-Za-z]+", "x", re.sub(r"[0-9]", "0", value[:80]))
    return f"{key.casefold()} | {shape}"


def dataset(path: Path):
    label_file = path / "labels.jsonl"
    if not label_file.exists():
        generate(path)
    return [json.loads(line) for line in label_file.read_text(encoding="utf-8").splitlines()]


def train(labels):
    examples = [(feature(s["key"], s["value"]), s["field"] or "other")
                for doc in labels if doc["split"] == "train" for s in doc["spans"]]
    x, y = zip(*examples)
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)),
        LogisticRegression(C=8, max_iter=300, random_state=42),
    ).fit(x, y)


def extract(kind: str, candidates: list[Candidate], model=None, threshold=0.42) -> dict:
    by_field = defaultdict(list)
    probabilities = model.predict_proba([feature(row.key, row.value) for row in candidates]) if model is not None and candidates else ()
    for index, row in enumerate(candidates):
        if model is None:
            field = next((field for field in SCHEMAS[kind] if re.search(RULES[field], row.key, re.I)), None)
            score = 1.0
        else:
            probability = probabilities[index]
            best = int(probability.argmax())
            field, score = model.classes_[best], float(probability[best])
        if field in SCHEMAS[kind] and score >= threshold:
            by_field[str(field)].append({**asdict(row), "score": score})
    chosen = {}
    for field, options in by_field.items():
        best = max(options, key=lambda option: option["score"])
        conflicting = any(
            option["value"] != best["value"] and (
                option["key"].casefold() == best["key"].casefold()
                or best["score"] - option["score"] < 0.08
            )
            for option in options
        )
        if not conflicting:
            chosen[field] = best
    return chosen
