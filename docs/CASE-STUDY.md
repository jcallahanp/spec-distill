# Case study: when is a cheap model enough?

**Task.** Turn one discovery-call transcript into a call-to-spec requirements record: JSON matching a strict schema, every requirement and constraint backed by a verbatim quote with speaker and timestamp, EARS statements, coverage of ten topics, open questions for every gap, conflicts with both sources.

**Question.** How close does a small model you can host yourself get to frontier models on this one task, and what does each option cost? The point is not "a small model beats Claude". It is a measured answer to "when is a cheap model enough".

## Why a model you own (the business reason)

- **Data handling.** Discovery calls carry customer system names, volumes, budgets and security details. A self-hosted model keeps them off third-party APIs, including providers in other jurisdictions. For many enterprise buyers this decides the architecture before cost does.
- **Stability.** Pinned weights in a private repo give the same record for the same input next quarter. Hosted models are updated and retired on the vendor's schedule.
- **Cost at volume.** On one rented A100 the student runs at about $4.7 per 1,000 calls when kept busy (measured), versus about $410 for Fable 5.2 and $146 for Sonnet 5.5 at list price.
- **Fit to the contract.** The model learns the schema, ID and quoting rules directly and is scored by the same deterministic checks the product runs.

## What was built

1. **Scenarios** — a taxonomy of 12 industries, 16 system pairs (Shopify→NetSuite, Workday→ADP, EDI→SAP …), 3 lengths, 3 messiness levels and 12 difficulty traits (changed minds, conflicting speakers, vague numbers, phased scope, small talk full of numbers …). A seeded sampler draws scenario specs.
2. **Teacher** — DeepSeek V4.1 Flash (terms explicitly allow training on outputs) writes each fictional transcript, then labels it with the exact call-to-spec prompt. Deterministic checks gate every label; failures go back to DeepSeek with the check output (up to 3 tries).
3. **Gate** — schema + quote + timestamp + ID + coverage checks, MinHash near-duplicate filter, and a provenance check proving zero Claude-written records in train/dev.
4. **Student** — Qwen3 8B, LoRA r=32, trained on Hugging Face Jobs (A100), served with vLLM, weights in a private repo.
5. **One scorer** — locked 50-call test set (sha256), 10 Claude-written adversarial cases (test only), requirement/constraint F1 against two references (DeepSeek and Fable labels), schema validity, call-to-spec's own checks imported from its repo, verbatim-quote errors, latency, $ per 1,000 calls.
6. **One improvement loop** — a Claude subagent analysed the student's errors; 110 targeted DeepSeek scenarios were added; retrained once.

## Results

See `results/v3/table.md` (produced by `make eval`) and the results page `docs/page/index.html`.

| | Fable 5.2 | Sonnet 5.5 | Haiku 5.5 | DeepSeek V4.1 Flash | **Student v2** | Student v1 | Qwen3 8B base |
|---|---|---|---|---|---|---|---|
| Req F1 (vs Fable labels) | 0.89 | 0.86 | 0.79 | 0.74 | 0.80 | 0.70 | 0.59 |
| Schema-valid | 100% | 98% | 86% | 78% | 92% | 72% | 56% |
| Passes call-to-spec checks, 1st try | 98% | 94% | 66% | 56% | 44% | 28% | 2% |
| Hard cases req F1 | 0.92 | 0.91 | 0.91 | 0.85 | 0.79 | 0.83 | 0.80 |
| $ per 1,000 calls | $410.29 | $145.59 | $12.40 | $9.62 | $3.80 | $4.73 | $4.67 |

**Reading it:** fine-tuning took Qwen3 8B from unusable (56% valid JSON, 2% passing the product's checks, ~1 invented quote per call) to a Haiku-class extractor: requirement F1 0.80 vs Haiku's 0.79, 92% valid, 91.5% of individual call-to-spec checks passed (Haiku 84%), 16× fewer non-verbatim quotes, at $3.80 per 1,000 calls on a busy A100 (Haiku $12.40 list, Fable $410). With call-to-spec's single retry (the product's real path), 72% of records pass every check (Haiku 66% first try; Claude rows were not re-run with retry, to avoid further API spend). Sonnet 5.5 and Fable 5.2 remain more accurate, and frontier models still lead on the 10 deliberately adversarial calls (student 0.79, Haiku 0.91). Verdict: a cost- and data-control option for first-pass extraction behind the product's checks, retry and human review, not a replacement for Sonnet or Fable.

## Rules kept

- No Claude-written content in training data (Anthropic terms). Claude wrote code, taxonomy, prompts, test-only adversarial calls, graded and analysed; this is disclosed here.
- Test set locked after the split; training code never reads it (asserted in the training job).
- All data fictional. No real people or companies.
- Budget cap $60, tracked per call in `results/ledger.jsonl`.

## Honest limits

- Synthetic calls written by one model family; real calls are messier.
- References are model labels, not human gold; DeepSeek and Fable agree at requirement F1 0.85, so differences below a few points are noise.
- Extra data in the loop was weighted from test-set errors (optimistic); the adversarial set was not used and is the cleaner before/after check.
- Single-call extraction only; call-to-spec's merge mode is not covered.
- Claude latency comes from 1–2 API calls per model (API billing was stopped mid-run by design); student latency is GPU-local with no network hop.
- Claude baselines were billed through the Anthropic API ($17.49) before the project rule moved all Claude work to the Max plan.
