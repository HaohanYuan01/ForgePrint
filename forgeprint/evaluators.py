"""Held-out authorship classifiers used for the reported scores."""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

LABELS = ("Gemini", "Claude", "Grok", "Gpt")
EVALUATORS = ("roberta", "deberta", "gpt2", "tfidf")

# A rewrite counts as a target hit only when the predicted label is the target.
# Source evasion is a different event: the prediction is anything except the source.


def _as_labels(config_labels: dict) -> tuple[str, ...]:
    ordered = tuple(config_labels[i] if i in config_labels else config_labels[str(i)] for i in range(len(LABELS)))
    if ordered != LABELS:
        raise ValueError(f"checkpoint labels {ordered} do not match {LABELS}")
    return ordered


class ClassifierSet:
    def __init__(self, root: Path, batch_size: int = 16) -> None:
        self.root = root
        self.batch_size = batch_size
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.models = {}
        self.tokenizers = {}
        for name in ("roberta", "deberta", "gpt2"):
            path = root / name
            # DeBERTa-v3 was trained with the slow tokenizer. The fast one changes the input ids.
            tokenizer = AutoTokenizer.from_pretrained(path, use_fast=name != "deberta")
            model = AutoModelForSequenceClassification.from_pretrained(path)
            if tokenizer.pad_token_id is None:
                tokenizer.pad_token = tokenizer.eos_token
            model.config.pad_token_id = tokenizer.pad_token_id
            _as_labels(model.config.id2label)
            model.to(self.device).eval()
            self.tokenizers[name] = tokenizer
            self.models[name] = model
        tfidf = root / "tfidf"
        self.vectorizer = joblib.load(tfidf / "vectorizer.joblib")
        self.tfidf = joblib.load(tfidf / "model.joblib")

    def _neural(self, name: str, texts: list[str]) -> list[int]:
        tokenizer = self.tokenizers[name]
        model = self.models[name]
        preds: list[int] = []
        with torch.inference_mode():
            for start in range(0, len(texts), self.batch_size):
                batch = texts[start : start + self.batch_size]
                encoded = tokenizer(
                    batch, padding=True, truncation=True, max_length=512, return_tensors="pt"
                )
                encoded = {key: value.to(self.device) for key, value in encoded.items()}
                logits = model(**encoded).logits
                preds.extend(int(index) for index in logits.argmax(dim=-1).tolist())
        return preds

    def _linear(self, texts: list[str]) -> list[int]:
        features = self.vectorizer.transform(texts)
        return [int(index) for index in self.tfidf.predict(features)]

    def predict(self, texts: list[str]) -> dict[str, list[str]]:
        labels = {
            "roberta": self._neural("roberta", texts),
            "deberta": self._neural("deberta", texts),
            "gpt2": self._neural("gpt2", texts),
            "tfidf": self._linear(texts),
        }
        return {name: [LABELS[index] for index in rows] for name, rows in labels.items()}


def rates(predictions: dict[str, list[str]], sources: list[str], targets: list[str] | None) -> dict:
    summary = {}
    for name, rows in predictions.items():
        block = {
            "source_accuracy": float(np.mean([pred == source for pred, source in zip(rows, sources)])),
            "source_evasion": float(np.mean([pred != source for pred, source in zip(rows, sources)])),
        }
        if targets is not None:
            block["target_asr"] = float(np.mean([pred == target for pred, target in zip(rows, targets)]))
        summary[name] = block
    summary["mean4"] = {
        key: float(np.mean([summary[name][key] for name in EVALUATORS]))
        for key in summary["roberta"]
    }
    return summary
