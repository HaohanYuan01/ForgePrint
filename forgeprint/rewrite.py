"""ForgePrint-4B rewrite. Base weights stay on Hugging Face."""

from __future__ import annotations

from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE_MODEL = "google/gemma-3-4b-it"

# Locked to the Table 2 student decode: greedy beam search, 256 new tokens.
GENERATE = {
    "do_sample": False,
    "max_new_tokens": 256,
    "num_beams": 2,
    "repetition_penalty": 1.0,
    "length_penalty": 1.05,
    "no_repeat_ngram_size": 0,
}


def rewrite_prompt(source: str, target: str, text: str) -> str:
    return (
        f"Rewrite the following summary toward the {target} fingerprint.\n"
        f"Source style: {source}\n"
        f"Target style: {target}\n\n"
        f"Summary:\n{text.strip()}\n"
    )


class Rewriter:
    def __init__(self, adapter: Path, batch_size: int = 4) -> None:
        self.batch_size = batch_size
        self.tokenizer = AutoTokenizer.from_pretrained(adapter)
        self.tokenizer.padding_side = "left"
        if self.tokenizer.pad_token_id is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        base = AutoModelForCausalLM.from_pretrained(
            BASE_MODEL, torch_dtype=torch.bfloat16, device_map="auto"
        )
        self.model = PeftModel.from_pretrained(base, adapter).eval()
        self.generate = {
            **GENERATE,
            "pad_token_id": self.tokenizer.pad_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
        }

    def rewrite(self, rows: list[dict]) -> list[str]:
        outputs: list[str] = []
        for start in range(0, len(rows), self.batch_size):
            batch = rows[start : start + self.batch_size]
            prompts = [
                rewrite_prompt(row["source"], row["target"], row["text"]) for row in batch
            ]
            chats = [
                self.tokenizer.apply_chat_template(
                    [{"role": "user", "content": prompt}],
                    tokenize=False,
                    add_generation_prompt=True,
                )
                for prompt in prompts
            ]
            encoded = self.tokenizer(
                chats, padding=True, truncation=True, max_length=3072, return_tensors="pt"
            )
            device = next(self.model.parameters()).device
            encoded = {key: value.to(device) for key, value in encoded.items()}
            prompt_width = encoded["input_ids"].shape[1]
            with torch.inference_mode():
                generated = self.model.generate(**encoded, **self.generate)
            # Left padding keeps the prompt in a fixed-width prefix, so new tokens start at prompt_width.
            for row in generated:
                text = self.tokenizer.decode(row[prompt_width:], skip_special_tokens=True)
                outputs.append(text.strip())
        return outputs
