# spec-distill

I fine-tuned a small open model (Qwen3 8B) to turn sales discovery-call transcripts into [call-to-spec](https://github.com/jcallahanp/call-to-spec) requirements records, and measured it against Claude and its DeepSeek teacher on accuracy and cost.

**Results page:** https://jcallahanp.github.io/spec-distill/page/ · **Write-up:** [docs/CASE-STUDY.md](docs/CASE-STUDY.md) · **Model:** [jcallahanp/spec-distill-qwen3-8b-merged-v2](https://huggingface.co/jcallahanp/spec-distill-qwen3-8b-merged-v2)

| Model (50 test calls, first attempt) | Requirement F1 | Valid JSON | $ per 1,000 calls |
|---|---|---|---|
| Claude Fable 5.2 | 0.89 | 100% | $205 |
| Claude Sonnet 5.5 | 0.86 | 98% | $73 |
| **Qwen3 8B, fine-tuned** | **0.80** | **92%** | **$3.80** |
| DeepSeek V4.1 Flash (teacher) | 0.74 | 78% | $9.62 |
| Qwen3 8B, untrained | 0.59 | 56% | $4.67 |

Costs are for batch processing (Claude at Batch API prices). DeepSeek ran out of output tokens on 10 of its 50 calls, which count as failures; on the 40 it finished it scored 0.85. See the case study for how each number was measured and for the limits.

## Layout

| Path | What it is |
|---|---|
| `data/` | 550 fictional calls with DeepSeek-written labels (train, dev, locked test with `test.lock`), plus 10 Claude-written adversarial test calls |
| `scripts/` | scenario sampler, DeepSeek teacher, data and provenance checks, train/test split, budget ledger |
| `train/train_lora.py` | LoRA training job (Hugging Face Jobs, TRL) |
| `eval/` | one scorer for every model, report builder, vLLM inference job |
| `results/` | every model's raw outputs and scores (`results/v3/table.md` is the final table) |
| `reference/` | read-only copy of call-to-spec's schema, prompt and checks |
| `docs/` | case study, model card, architecture, results page source, design system, UI audit |

## Reproduce

```
make eval     # rescore every model from stored outputs (no paid calls)
make checks   # data checks, provenance (no Claude text in training), test-set lock
make page     # rebuild docs/page/index.html from results/
```

All data is synthetic and fictional. No real people, companies or customer calls.

## Licence

Code: MIT. Model weights follow Qwen3's Apache 2.0 licence. Training data was written by DeepSeek V4.1 Flash, whose terms allow training other models on its outputs.
