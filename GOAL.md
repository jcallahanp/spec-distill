# GOAL — spec-distill

Show, with honest numbers, when a small fine-tuned open model is good enough to turn a discovery-call
transcript into a call-to-spec requirements JSON — versus frontier models — and what each costs.

## Finished deliverable
1. Private repo `jcallahanp/spec-distill`; `make eval MODEL=<name>` reproduces every number.
2. A LoRA fine-tuned small model (main: Qwen3 8B, stretch: Qwen3 4B; John 2026-12-04, because Bedrock CMI does not support Qwen 3.5)
   on Hugging Face (PRIVATE), evaluated on a rented HF Jobs GPU with vLLM (AWS dropped by John 2026-12-04: account not activated).
3. Results table on the locked 50-call test set:
   Claude Fable 5.2, Claude Sonnet 5.5, Claude Haiku 5.5, base small model (zero-shot), fine-tuned small model.
   Columns: schema-valid %, requirement F1, constraint F1, hallucinated items / call, p50/p95 latency, $ per 1,000 calls.
4. One error-analysis loop: find the student's weak categories, add teacher data for them, retrain once, show before/after.
5. Write-up: model card, case study (`docs/CASE-STUDY.md`), chart, architecture diagram, 90-second demo script.

## Done means
- Every number traces to a file in `results/` produced by `make eval`.
- Teardown done: no GPU job or endpoint running, nothing billing. Cost report in `results/cost.md`.
- John has approved anything before it becomes public (nothing is public by default).
