---
base_model: Qwen/Qwen3-8B
license: apache-2.0
tags: [lora, requirements-extraction, synthetic-data]
---
# spec-distill Qwen3 8B (v2) — discovery call → call-to-spec requirements JSON

**Private research model. Not for public release without approval.**

- **Task:** one discovery-call transcript (`[HH:MM:SS] Speaker: text` lines) → a call-to-spec v2 requirements record (JSON). Single-call mode only (merge mode not trained).
- **Base:** Qwen/Qwen3-8B (Apache-2.0). LoRA r=32, alpha 64, all attention+MLP projections. 3 epochs, lr 1e-4 cosine, completion-only loss, bf16, 1× A100 on Hugging Face Jobs (85 min).
- **Repos (private):** adapter `jcallahanp/spec-distill-qwen3-8b-lora-v2`, merged `jcallahanp/spec-distill-qwen3-8b-merged-v2`. v1: same names without `-v2`.
- **Training data:** 410 fictional calls (300 + 110 targeted), transcripts and labels written by DeepSeek V4.1 Flash (terms allow training on outputs), every label passing call-to-spec's deterministic checks. Zero Claude-written records (`scripts/provenance_check.py`). Dev 50.
- **Prompt:** system = `reference/prompts/extract.md` + schema (see `eval/prompt.py`); user = `Transcript (call 1):\n\n<transcript>`; Qwen3 chat template with `enable_thinking=False`; greedy decoding.
- **Results (locked 50-call test, `results/v3/table.md`):** requirement F1 0.80 vs Fable labels (Haiku 5.5 0.79, Sonnet 5.5 0.86, Fable 5.2 0.89); 92% schema-valid; 44% pass all call-to-spec checks first try; 0.06 non-verbatim quotes per call; hard cases F1 0.79; ~$3.80 per 1,000 calls on a busy A100 ($2.50/h, 529 calls/h).
- **Known issues:** occasional repetition loops on calls with many requirements (2/50); topic_coverage ↔ open_questions bookkeeping misses; weaker on adversarial calls than Claude models.
- **Intended use:** first-pass extraction behind call-to-spec's checks, one retry, and human review. Not for unattended decisions.
- **Data:** all synthetic and fictional; no real people or companies.
