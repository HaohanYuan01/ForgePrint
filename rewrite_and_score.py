"""Rewrite with ForgePrint-4B, then score source evasion and target success."""

import argparse
import json
from pathlib import Path

from forgeprint import LABELS, ClassifierSet, Rewriter, rates


def load_rows(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        text = str(row.get("text") or row.get("original_text") or "").strip()
        source = str(row["source"])
        target = str(row["target"])
        if source not in LABELS or target not in LABELS:
            raise SystemExit(f"source and target must be in {LABELS}")
        if source == target:
            raise SystemExit("source and target must differ")
        if not text:
            raise SystemExit("each row needs text")
        rows.append({"id": row.get("id"), "source": source, "target": target, "text": text})
    if not rows:
        raise SystemExit(f"no rows in {path}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--adapter", type=Path, default=Path("checkpoints/forgeprint-4b"))
    parser.add_argument("--evaluators", type=Path, default=Path("checkpoints/evaluators"))
    parser.add_argument("--batch-size", type=int, default=4)
    args = parser.parse_args()
    rows = load_rows(args.input)
    rewrites = Rewriter(args.adapter, args.batch_size).rewrite(rows)
    predicted = ClassifierSet(args.evaluators, batch_size=16).predict(rewrites)
    summary = rates(
        predicted,
        [row["source"] for row in rows],
        [row["target"] for row in rows],
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for index, row in enumerate(rows):
            handle.write(json.dumps({
                "id": row["id"],
                "source": row["source"],
                "target": row["target"],
                "rewrite": rewrites[index],
                "predictions": {name: rows_for_name[index] for name, rows_for_name in predicted.items()},
            }, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
