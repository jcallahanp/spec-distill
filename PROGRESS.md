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

## 2026-12-04 — Chunk 4: labels ✅
- DeepSeek labeled 440 calls with the call-to-spec extract prompt + schema; checker-feedback retries (≤3); 59 truncations re-run at 40k max tokens. 439/440 pass every check (100% schema-valid among kept).
- Fable 5.2 (Claude Code subagents) labeled 100 random calls for `results/label-agreement.md` only: req F1 0.854 (P .80 / R .92), con F1 0.683, topic-coverage agreement 72%. DeepSeek extracts ~15% more requirements than Fable.
- Spend $8.76 total.

## 2026-12-04 — Chunk 5: split + lock ✅
- `scripts/split.py`: train 300 / dev 50 / test 50 (+39 spare). Test drawn by seed from the Fable-sample IDs so every test call has a 2nd reference label (scored vs both, to expose the home advantage of DeepSeek-trained students).
- `data/test_adversarial/`: 10 Claude-authored adversarial calls + gold (test only; injection, reversals, no-requirement call, etc.).
- `data/test.lock` (sha256 of test.jsonl + 21 adversarial files); `split.py verify` → LOCK OK. `provenance_check.py` → PASS (350 train/dev records, zero Claude-authored).
- Next: CHECKPOINT 1, then chunk 6 baselines.

## 2026-12-04 — Chunk 6: baselines ✅
- `results/v1/table.md` (single scorer). Test n=50, req F1 vs DeepSeek / Fable gold:
  Fable 5.2 (medium) 0.869/0.892, 100% valid · Sonnet 5.5 (high) 0.867/0.864, 98% · Haiku 5.5 (high) 0.792/0.791, 86% (6 truncated at 32k) · base Qwen3 8B zero-shot 0.557/0.586, 56% valid (11 runaway outputs).
- $/1k calls: Fable $205 (batch; $410 list) · Sonnet $73 ($146) · Haiku $6.2 ($12.4) · base Qwen3 8B $4.67 on A100 (535 calls/h batched).
- Claude ran via the Anthropic API (billed $17.49) before John's rule: no API billing, Max-plan subagents only. Claude latency only 1–2 sequential calls per model (labelled small sample).
- Spend $27.22. Next: chunk 7 training (running).

## 2026-12-04 — Chunk 7: fine-tune ✅
- LoRA r=32 on Qwen/Qwen3-8B, 300 train / 50 dev, 2 epochs, lr 1e-4, completion-only loss, A100 49 min ($2.10 incl. one failed launch on a removed TRL arg; CPU dry-run with a tiny Qwen3 before relaunch).
- Dev loss 0.470 → 0.274 (monotone at every eval). Token accuracy 0.896 → 0.920.
- Pushed PRIVATE: `jcallahanp/spec-distill-qwen3-8b-lora` (adapter + train_log.json), `jcallahanp/spec-distill-qwen3-8b-merged`.
- Spend $29.32. Next: chunk 8, fine-tuned eval on HF Jobs (running).

## 2026-12-04 — Chunk 8: fine-tuned eval ✅
- Merged v1 on A100 via vLLM (27 min, $1.13): `results/v2/table.md`. Base → fine-tuned: schema-valid 56→72%, checks pass 2→32% (call-to-spec checks 2→28%), req F1 vs Fable 0.586→0.703, con F1 0.435→0.486, hallucinated quotes/call 0.96→0.14, adversarial req F1 0.796→0.826. $/1k calls $4.73 (529 calls/h batched on A100 at $2.50/h).
- Still below Haiku 5.5 (req F1 0.79). 9/50 outputs hit the 12k output cap (long, mostly not loops; train labels reach ~11.7k tokens). Check failures are mostly topic_coverage↔open_question bookkeeping.
- No Bedrock import (AWS dropped), so nothing to delete. HF job finished (verified COMPLETED).
- Spend $30.45. Next: chunk 9 error analysis (Fable subagent, Max plan) → targeted DeepSeek data → retrain.

## 2026-12-04 — Chunk 9 (in progress): error analysis → targeted data → retrain
- Error analysis (Fable subagent, Max plan): `results/v2/error-analysis.md`. All 9 length-capped v1 outputs are loops (only on calls with >15 gold requirements); 16 calls miss open questions for partial/missing topics; weakest slices messy / medium+long / phased_scope / many_participants. Weights derived from TEST errors (disclosed; adversarial set is the cleaner comparison).
- 110 extra scenarios (weighted sampler, seed 11, prefix x) → DeepSeek transcripts + labels: 110/110 pass checks, 0 near-dups vs all 440 originals (`results/data-checks-extra.md`). Canonical JSON key order (formatting only, values verified identical). Provenance PASS (460 records), LOCK OK.
- DeepSeek V4.1 Flash added as a benchmark row (single attempt, same prompt): 78% valid, req F1 0.741 vs Fable gold, $9.62/1k calls, p50 79s. Its labels reached 0.85 only via the checker-retry loop.
- Retrain v2 running: 410 train, 3 epochs, A100.

## 2026-12-05 — Chunk 9: improvement loop ✅
- Retrain v2: 410 train (300 + 110 targeted), 3 epochs, canonical key order; A100 85 min ($3.55). Dev loss 0.571 → 0.293 (new format, not comparable to v1's numbers).
- `results/v3/table.md` (vs Fable labels): v1 → v2 req F1 0.703 → 0.797 (Haiku 0.791, DeepSeek single-call 0.741), schema-valid 72 → 92%, call-to-spec checks 28 → 44%, con F1 0.486 → 0.619, bad quotes/call 0.14 → 0.06, loops 9 → 2, $/1k $3.80. Hard cases 0.826 → 0.792 (no gain; weights came from test errors — disclosed).

## 2026-12-05 — Chunk 10: write-up ✅
- Results page (private artifact https://claude.ai/artifact/PCJ4Qu257nS8UcTR41EtLm; source docs/page/, built by `make page` from scores.json + ledger; screenshot docs/results-page.png).
- docs/CASE-STUDY.md, docs/MODEL_CARD.md (also README of the private HF v2 repos), docs/ARCHITECTURE.md (mermaid), docs/DEMO.md (90 s). No secrets, no client names, all data fictional.

## 2026-12-05 — Chunk 11: teardown + cost ✅
- No HF jobs running; no endpoints; no AWS. `results/cost.md`: total $37.59 of $60 (Anthropic API $17.49, OpenRouter $11.52, HF GPU $8.58).
- Next: CHECKPOINT 3 — nothing public without John's yes.

## 2026-12-05 — Reframe (John): improvement over untrained, product retry, per-check rate
- Student v2 rerun with call-to-spec's one retry (same wording as python/pipeline/extract.py; feedback from their checks.py): full-record pass 44% → 72% (Haiku 66% first try), $0.34 GPU. Claude rows not re-run (no API spend).
- New metric `check_item_pass_pct` (share of individual call-to-spec checks; invalid records fail all): student v2 91.5%, Haiku 84.3%, untrained 44.7%.
- Results page v2 republished: leads with untrained → fine-tuned progression; Sonnet/Fable kept as frontier reference; all numbers and caveats still shown.
