"""Score source summaries with the four held-out classifiers."""

import argparse
import json
from pathlib import Path

from forgeprint import LABELS, ClassifierSet, rates


def load_rows(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        text = str(row.get("text") or row.get("original_text") or "").strip()
        source = str(row["source"])
        if source not in LABELS:
            raise SystemExit(f"source must be one of {LABELS}, got {source}")
        if not text:
            raise SystemExit("each row needs text")
        rows.append({"id": row.get("id"), "source": source, "text": text})
    if not rows:
        raise SystemExit(f"no rows in {path}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evaluators", type=Path, default=Path("checkpoints/evaluators"))
    parser.add_argument("--batch-size", type=int, default=16)
    args = parser.parse_args()
    rows = load_rows(args.input)
    predicted = ClassifierSet(args.evaluators, args.batch_size).predict([row["text"] for row in rows])
    summary = rates(predicted, [row["source"] for row in rows], None)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for index, row in enumerate(rows):
            handle.write(json.dumps({
                "id": row["id"],
                "source": row["source"],
                "predictions": {name: rows_for_name[index] for name, rows_for_name in predicted.items()},
            }, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
