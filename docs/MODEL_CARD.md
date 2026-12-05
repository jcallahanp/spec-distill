---
base_model: Qwen/Qwen3-8B
license: apache-2.0
language: [en]
tags: [lora, requirements-extraction, synthetic-data, distillation]
---
# spec-distill: Qwen3 8B fine-tuned to write call specs (v2)

Reads one sales discovery-call transcript and returns a [call-to-spec](https://github.com/jcallahanp/call-to-spec) requirements record as JSON. Every requirement is backed by a verbatim quote, a speaker and a timestamp. Code, data and results: https://github.com/jcallahanp/spec-distill

## Results

Same 50 locked test calls, first attempt for every model, scored against Claude Fable 5.2's labels.

| Model | Requirement F1 | Valid JSON | Invented quotes per call | $ per 1,000 calls |
|---|---|---|---|---|
| Claude Fable 5.2 | 0.89 | 100% | 0.00 | $205 |
| Claude Sonnet 5.5 | 0.86 | 98% | 0.00 | $73 |
| **This model** | **0.80** | **92%** | **0.06** | **$3.80** |
| Qwen3 8B, untrained | 0.59 | 56% | 0.96 | $4.67 |

Costs are for batch processing: Claude at Batch API prices, this model on one A100 at $2.50 an hour kept busy (about 658 calls an hour). One call at a time it is about $36 per 1,000 calls.

## Use

- **Input format.** The system prompt is call-to-spec's `extract.md`, followed by "Return ONLY one JSON object that validates against this JSON Schema", then the schema (see `eval/prompt.py` and `build/jobin_eval/system.txt` in the repo). The user message is `Transcript (call 1):\n\n<transcript>`, with lines formatted `[HH:MM:SS] Speaker: text`.
- **Decoding.** Use the Qwen3 chat template with `enable_thinking=False` and greedy decoding (temperature 0). Allow up to 12,000 output tokens.
- **vLLM example:** `vllm serve jcallahanp/spec-distill-qwen3-8b-merged-v2 --max-model-len 32768 --default-chat-template-kwargs '{"enable_thinking": false}' --override-generation-config '{"temperature": 0}'`

## Training

- **Data:** 410 fictional calls, with transcripts and labels written by DeepSeek V4.1 Flash, whose terms allow training on its outputs. Every label passed call-to-spec's deterministic checks. No Claude-written text.
- **Method:** LoRA r=32, alpha 64, on all attention and MLP projections. 3 epochs, learning rate 1e-4 (cosine), completion-only loss, bf16, on one A100 with Hugging Face Jobs.
- **Repos:** adapter `jcallahanp/spec-distill-qwen3-8b-lora-v2`, merged weights `jcallahanp/spec-distill-qwen3-8b-merged-v2`.

## Limits

- It handles one call at a time; merge mode (updating a record from a follow-up call) is not trained.
- Trained and tested on synthetic calls. Real calls will be messier.
- Claude Sonnet and Fable are more accurate. Use it for first-pass extraction behind call-to-spec's checks, its single retry, and human review.
- Calls with many requirements occasionally fall into a repetition loop (2 of 50 test calls).
- All training and test data is fictional. No real people or companies.
