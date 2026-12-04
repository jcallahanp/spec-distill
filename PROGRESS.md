# PROGRESS
(append one dated entry per finished chunk: what was done, check result, spend so far, next)

## 2026-12-04 — Chunk 1: setup ✅
- venv (.venv), `scripts/budget.py` ledger + $60 cap, `eval/checks.py` (copy of call-to-spec checks), `scripts/teacher.py` (DeepSeek via OpenRouter, cached).
- Smoke calls logged in `results/ledger.jsonl`: Claude Fable 5.2 / Sonnet 5.5 / Haiku 5.5 (Anthropic API), DeepSeek V4.1 Flash-1017 (OpenRouter). HF CLI logged in (whoami ok).
- `docs/VERIFY.md`: prices, licences, ToS with URLs. DeepSeek ToS allows distillation.
- John's decisions: DeepSeek-only labels (Kimi dropped, ToS §3.2(5)); Fable labels ~100 calls for agreement only; student Qwen3 8B; Claude via Anthropic API; AWS dropped (account not activated) → no Ergo, no Bedrock CMI, student eval on HF Jobs.
- Keys: OPENROUTER_API_KEY ($25 key limit), HF_TOKEN (prefer hf CLI login). OpenRouter account credit balance shows $0 — may need a top-up before bulk generation.
- Spend: $0.0004. Next: chunk 2 review, chunk 3 generation.

## 2026-12-04 — Chunk 2: data design ✅
- `data/taxonomy.json`: 12 industries, 16 system pairs (with industry fit), 3 lengths, 3 messiness levels, 12 difficulty traits. Designed by Claude (allowed).
- `scripts/scenarios.py` → `data/scenarios.jsonl` (440, seed 7, invented names). `prompts/transcript.md` (teacher prompt, Claude-written: allowed).
- Labels use the same `reference/prompts/extract.md` + schema every model gets. Pilot (2 calls): both labels 100% check-pass on attempt 2; first-attempt misses were ID formats / cross-refs, fixed by checker-feedback retry (no Claude in the loop).
- Pilot cost: transcript ≈ $0.005, label ≈ $0.015 → 440 ≈ $9. Spend $0.07. OpenRouter credit $10 (John).
- Next: chunk 3, generate 440 transcripts.

## 2026-12-04 — Chunk 3: transcripts ✅
- 440 DeepSeek V4.1 Flash-1017 transcripts in `data/raw/transcripts.jsonl`, provenance on every record, format-validated (speakers, timestamps, turn count) with up to 4 tries.
- `scripts/data_checks.py` → `results/data-checks.md`: PASS. 0 near-dups (MinHash Jaccard ≥0.5), lines short 16/21/49, medium 24/32/75, long 38/46/66; 12 industries, 16 system pairs; no integration-vendor names; org-name scan shows only invented names.
- Spend $1.47 total. Next: chunk 4 labels.
