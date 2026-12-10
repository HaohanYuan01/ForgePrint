# ForgePrint

Forging LLM Authorship Fingerprints with Targeted Rewriting

Haohan Yuan, Simin Chen, Xi Niu, Hanqing Guo, Depeng Xu, Haopeng Zhang

**Paper:** <https://arxiv.org/abs/2609.38831> &nbsp;·&nbsp; **Project page:** <https://haohanyuan01.github.io/ForgePrint/>

Model-attribution classifiers can identify which LLM produced a text, and on
unmodified summaries our evaluator suites are 85.9% accurate. That accuracy does
not survive deliberate rewriting: under *targeted fingerprint transfer* a
rewriter moves the classifier's verdict from the true source to a **chosen**
other model while preserving the content — 60.8% of the time across four
domains, and 70.2% on CNN/DM, against held-out classifiers the attack never
queries. Fingerprint detectability is not source authenticity.

## Repository layout

| Path | Contents |
| --- | --- |
| `forgeprint/` | Classifier suite and rewriter. |
| `score_source.py` | Score text with the classifiers only. |
| `rewrite_and_score.py` | Rewrite toward a target, then score. |
| `examples/` | One-line example inputs for each script. |
| `web/` | Source of the project page (Astro). See [`web/README.md`](web/README.md). |
| `.github/workflows/` | Builds `web/` and deploys it to GitHub Pages. |

## What is released

- **Four held-out authorship classifiers** — CNN/DM RoBERTa, DeBERTa-v3, GPT-2,
  and a TF-IDF linear SVM. Label order is Gemini, Claude, Grok, Gpt. They were
  trained on a split disjoint from the reported test set, and the attack never
  queries them. Public at
  [HaohanYuan01/ForgePrint-detectors](https://huggingface.co/HaohanYuan01/ForgePrint-detectors).
- **ForgePrint-4B** — a LoRA adapter on `google/gemma-3-4b-it`. **Available on
  request** under the terms of the Ethics Statement in the paper; see
  [the model page](https://huggingface.co/HaohanYuan01/ForgePrint-4B).
- **This code** — inference only. Training code, optimizer state and attack logs
  are not released.

- **roberta-3detector** — a later source detector trained across CNN/DailyMail,
  ASQA and UltraChat at once, 87.4% accurate on the three held-out test sets
  combined. It is not one of the four and no number in the paper depends on it;
  it is there because it holds up across formats, which makes it the useful one
  to put in front of people. In the same repository, under
  `roberta-3detector/`.

There is **no public rewriting demo**. The
[detector demo](https://huggingface.co/spaces/HaohanYuan01/ForgePrint) runs
`roberta-3detector` alone and produces no rewritten text. These detectors key on
surface style, and the style a model falls into depends on the prompt it was
given, so accuracy on text produced with your own prompts may fluctuate.

## Setup

```bash
pip install -r requirements.txt
```

The classifiers need no credentials:

```bash
hf download HaohanYuan01/ForgePrint-detectors --local-dir checkpoints/evaluators
```

The rewriter needs two more steps. **Accept the Gemma terms** for
`google/gemma-3-4b-it`, which is gated on the Hub, and log in with
`hf auth login` — otherwise the first download fails with a 401. Then request
access to ForgePrint-4B and place it at `checkpoints/forgeprint-4b/`.

## Score source text

`score_source.py` runs the classifiers only. Each input row is a JSON object
with `source` and `text`.

```bash
python score_source.py --input examples/source.jsonl --output source_scored.jsonl
```

`source_accuracy` is the fraction of rows whose predicted label equals `source`.
The printed `mean4` is the unweighted mean over the four classifiers.

## Rewrite, then score

`rewrite_and_score.py` rewrites each summary toward `target`, then scores the
rewrite. Each row needs `source`, `target`, and `text`.

```bash
python rewrite_and_score.py --input examples/rewrite.jsonl --output rewrites.jsonl
```

Decoding is beam search with 2 beams, 256 new tokens, and length penalty 1.05,
matching Table 2 in the paper. The prompt names the source and target styles and
adds no operator profile.

`target_asr` is the fraction of rewrites predicted as `target`; `source_evasion`
is the fraction predicted as anything other than `source`. Both are averaged
over the four classifiers as `mean4`.

## Intended use, and what the license forbids

These artifacts are released for **research on the robustness of authorship
attribution**: measuring how far provenance signals survive paraphrasing, and
building detectors that hold up better. The paper's Ethics Statement sets the
terms under which the rewriter is shared.

ForgePrint-4B is a **Model Derivative of Gemma** and carries the
[Gemma Terms of Use](https://ai.google.dev/gemma/terms) and the
[Gemma Prohibited Use Policy](https://ai.google.dev/gemma/prohibited_use_policy).
That policy forbids generating and distributing content intended to
**misrepresent the provenance of generated content in order to deceive**. Those
restrictions bind every downstream user, and passing them on is a condition of
redistribution.

Using the rewriter to disguise the origin of text that is then presented as
something it is not falls outside both the intended use and the license.

## Licensing

| Part | License |
| --- | --- |
| Code in this repository | MIT, see [`LICENSE`](LICENSE) |
| Four held-out classifiers | MIT; fine-tuned from `roberta-base`, `deberta-v3-base`, `gpt2`, and scikit-learn |
| ForgePrint-4B LoRA | **Gemma Terms of Use**, inherited from `google/gemma-3-4b-it` |

## Citation

```bibtex
@misc{yuan2026forgeprint,
  title         = {Forging LLM Authorship Fingerprints with Targeted Rewriting},
  author        = {Yuan, Haohan and Chen, Simin and Niu, Xi and Guo, Hanqing and Xu, Depeng and Zhang, Haopeng},
  year          = {2026},
  eprint        = {2609.38831},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL}
}
```
