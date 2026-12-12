"""Compare field extraction against the rules baseline on held-out PDFs."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from .catalog import validate_hs
from .documents import read_candidates
from .extract import dataset, extract, train


def benchmark(root: Path):
    labels = dataset(root)
    model = train(labels)
    report = {"documents": {}, "methods": {}, "hs": {}, "model_errors": []}
    test_docs = [doc for doc in labels if doc["split"] == "test"]
    report["documents"] = dict(Counter(doc["kind"] for doc in test_docs))
    for name, extractor in (("rules", None), ("model", model)):
        counts = defaultdict(Counter)
        for doc in test_docs:
            source = read_candidates((root / doc["document"]).read_bytes())
            predicted = extract(doc["kind"], source, extractor)
            expected = {span["field"]: span["value"] for span in doc["spans"] if span["field"]}
            count = counts[doc["kind"]]
            for field, value in expected.items():
                guess = predicted.get(field, {}).get("value")
                outcome = "correct" if guess == value else "missed" if guess is None else "wrong"
                count[outcome] += 1
                if name == "model" and outcome != "correct":
                    report["model_errors"].append({
                        "document": doc["document"], "field": field, "expected": value, "got": guess,
                    })
        report["methods"][name] = {
            kind: {key: c[key] for key in ("correct", "missed", "wrong")}
            for kind, c in counts.items()
        }
    counts = Counter()
    for doc in test_docs:
        expected = doc["hs_check"]
        if expected is None:
            continue
        fields = {span["field"]: span["value"] for span in doc["spans"] if span["field"]}
        actual, _ = validate_hs(fields["hs"], fields["goods"])
        counts[expected] += 1
        counts["correct"] += actual == expected
        counts["incorrect_pass"] += actual == "matched" and expected != "matched"
    report["hs"] = dict(counts)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path(".runtime/dataset"))
    print(json.dumps(benchmark(parser.parse_args().dataset), ensure_ascii=False, indent=2))
