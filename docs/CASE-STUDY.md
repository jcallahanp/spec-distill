# Case study: fine-tuning a small open model to write call specs

**Task.** Turn a sales discovery-call transcript into a call-to-spec requirements record: JSON that matches a strict schema, with every requirement backed by a verbatim quote, a speaker and a timestamp.

**Question.** How close can a small model you run yourself get to Claude on this task, and what does each option cost?

## Why self-host

- **Data stays in-house.** Discovery calls contain customer system names, data volumes, budgets and security details. Calling DeepSeek, Sonnet or Fable sends every transcript to an outside provider. A self-hosted model runs on infrastructure you choose.
- **Fixed behaviour.** The weights change only when you retrain them. Hosted models change when the vendor updates them.
- **Cost.** With calls processed in batches, the fine-tuned model costs about $3.80 per 1,000 calls on one rented A100, against $9.74 for the DeepSeek API and $73 and $205 for the Sonnet 5.5 and Fable 5.2 Batch APIs. One call at a time, the same GPU costs about $36 per 1,000 calls.

## Results

All numbers come from the same 50 locked test calls, first attempt for every model, scored against Fable 5.2's labels (`results/v3/`).

| Model | Requirement F1 | Valid JSON | Invented quotes per call | $ per 1,000 calls |
|---|---|---|---|---|
| Claude Fable 5.2 | 0.89 | 100% | 0.00 | $205 |
| Claude Sonnet 5.5 | 0.86 | 98% | 0.00 | $73 |
| DeepSeek V4.1 Flash (teacher)¹ | 0.83 | 94% | 0.02 | $9.74 |
| **Qwen3 8B, fine-tuned** | **0.80** | **92%** | **0.06** | **$3.80** |
| Qwen3 8B, untrained | 0.59 | 56% | 0.96 | $4.67 |

Fine-tuning raised requirement F1 from 0.59 to 0.80 and valid JSON from 56% to 92%, and cut invented quotes from about one per call to 0.06. Fable, Sonnet and the DeepSeek teacher are still more accurate; the fine-tuned model is the cheapest to run.

1. DeepSeek is scored with a 40,000-token output limit, the limit it had when writing the training labels. With 24,000 tokens, 10 of its 50 answers ran out of space and its score fell to 0.74. The fine-tuned model used a 12,000-token limit; 2 of its answers ran out (repetition loops).

Costs are for batch processing: Claude at Batch API prices (half of list), DeepSeek at its API price, and the fine-tuned model on an A100 at $2.50 an hour kept busy (about 658 calls an hour). One call at a time, the same GPU works out to about $36 per 1,000 calls.

## How it was built

1. **Scenarios.** 12 industries, 16 system pairs (Shopify to NetSuite, Workday to ADP, EDI to SAP and others), three call lengths, three levels of messiness and 12 difficulty traits, such as a speaker changing their mind or small talk full of numbers. A seeded sampler draws a scenario for each call.
2. **Teacher.** DeepSeek V4.1 Flash wrote each fictional transcript, then labelled it with call-to-spec's own prompt. DeepSeek's terms allow training other models on its output.
3. **Checks.** Every label passed call-to-spec's deterministic checks (schema, quotes, IDs, topic coverage) before training. Failed labels went back to DeepSeek with the check output. A near-duplicate filter and a provenance check ran before every training run.
4. **Student.** Qwen3 8B with a LoRA adapter (r=32), trained on 410 calls on one A100 with Hugging Face Jobs and served with vLLM.
5. **Scoring.** One scorer for every model: a locked 50-call test set (sha256), requirement and constraint F1, schema validity, call-to-spec's own checks imported from its repo, invented quotes, latency and cost.
6. **One improvement round.** Claude read the first model's mistakes and chose which kinds of calls to add. DeepSeek wrote 110 more calls, and the model was retrained.

## How Claude was used

- Claude Code (Opus 5.5) ran the project. It wrote the code, the scenario list and the prompts DeepSeek used.
- Claude Fable 5.2 wrote the reference labels for the 50 test calls. Every model is scored against them.
- Claude Sonnet 5.5 and Fable 5.2 were run on the same 50 calls as benchmarks.
- After the first training round, Claude chose which kinds of calls to add. DeepSeek wrote them.
- No Claude-written text is in the training data. Anthropic's terms do not allow using Claude output to train other models.

## Limits

- All calls are synthetic. DeepSeek wrote them, and real calls will be messier.
- The reference labels were written by Fable 5.2, not by people.
- Fable, Sonnet and the DeepSeek teacher remain more accurate. Records should go through call-to-spec's checks and a human review before use.
- It handles one call at a time. Updating a record from a follow-up call is not covered yet.
- The extra calls in the improvement round were chosen by looking at test-set errors, which flatters the second model slightly.

## Reproduce

`make eval` recomputes every score from the stored model outputs without paid calls, `make checks` runs the data, provenance and test-lock checks, and `make page` rebuilds the results page.
