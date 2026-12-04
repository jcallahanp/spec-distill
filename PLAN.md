# PLAN — chunks. Finish one, pass its check, log it in PROGRESS.md, then the next.

| # | Chunk | Check that must pass |
|---|---|---|
| 1 | Setup: repo, venv, `.env` loading, `scripts/budget.py` ledger + cap, smoke call to each provider, verify (from official pages) model names, prices, licences/ToS allow training on teacher outputs, HF Jobs support for the student | One tiny call per provider succeeds and is logged in `results/ledger.jsonl`; `docs/VERIFY.md` lists each fact with source URL. STOP if a teacher's terms forbid training on outputs. |
| 2 | Data design: scenario taxonomy (industries, systems e.g. ERP/CRM/HR/EDI/e-com, call length, messiness, difficulty) + teacher prompts | `data/taxonomy.json` covers >=8 industries, >=10 system pairs; prompts reviewed against schema |
| 3 | Generate ~400 synthetic transcripts with DeepSeek V4.1 Flash | No dupes (near-dup check), length spread, no real people/companies, provenance on every record |
| 4 | Labels: DeepSeek labels all (retry until checks pass); Fable 5.2 subagents label a ~100-call sample for an agreement report only (never used to filter train/dev) | 100% schema-valid; agreement report in `results/label-agreement.md` |
| 5 | Split 300 train / 50 dev / 50 test; lock test (sha256 in `data/test.lock`); add Claude-written adversarial cases to `data/test_adversarial/` ONLY | Lock check passes; `scripts/provenance_check.py` proves train/dev contain zero Claude-authored records |
| — | **CHECKPOINT 1: message John** (data stats, sample of 3, agreement, spend so far). Continue unless he objects within the session. |
| 6 | Baselines: run Claude Fable 5.2 / Sonnet 5.5 / Haiku 5.5 (via Anthropic API)  and base student (HF Job, vLLM) on test | `results/v1/` table produced by the single scorer |
| 7 | Fine-tune student (LoRA) on rented GPU (HF Jobs preferred), push PRIVATE to HF | dev loss falls; adapter + merged weights on HF private |
| 8 | Run fine-tuned student on test in an HF Job (vLLM); $/1k calls from GPU $/h x measured throughput | `results/v2/` table; job finished (verify `hf jobs ps`) |
| 9 | Error analysis -> targeted extra teacher data -> retrain once -> retest | before/after table in `results/v3/` |
| — | **CHECKPOINT 2: message John** with the final table + spend. |
| 10 | Write-up: model card, CASE-STUDY.md, chart (near-black, one accent), architecture diagram (mermaid + svg), demo script | Reviewed against CLAUDE.md rules; no secrets, no client names |
| 11 | Teardown + cost report | no HF job or endpoint running; `results/cost.md` |
| — | **CHECKPOINT 3: ask John** before making anything public. |
