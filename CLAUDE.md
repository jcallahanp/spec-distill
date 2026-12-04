# spec-distill — rules for Claude

## Hard rules (never break)
1. **No Claude-written content in training data.** Anthropic's terms bar using Claude output to train other models.
   Train/dev transcripts AND labels come from DeepSeek only (John, 2026-12-04: Kimi dropped over its terms §3.2(5)).
   Claude Fable 5.2 (Claude Code subagents, Max plan) labels a ~100-call sample ONLY to measure agreement/quality, reported
   in results; Fable output never enters train/dev and is never used to select, filter or fix training examples.
   Every record carries `provenance: {author_model, prompt_id}`. `scripts/provenance_check.py` must pass before any training run.
   Claude MAY: write code, design the taxonomy, write teacher prompts, write TEST-ONLY adversarial calls, resolve TEST-label disputes,
   grade outputs, analyse errors, write docs. Disclose this in the case study.
2. **No Anthropic API billing** (John, 2026-12-04). All Claude work (labels for agreement, grading, error analysis,
   adversarial cases) runs as Claude Code subagents on the Max plan. Never call the Anthropic API with ANTHROPIC_API_KEY.
   (The chunk 6 baselines already billed ~$17.50 via the API before this rule; their results are kept.)
2b. **Budget cap $60 total.** Before every paid call/batch: `python scripts/budget.py check <est_usd>`; it exits non-zero if the cap
   would be crossed -> stop and message John. Log actual cost after each step.
3. **Test set is locked** after chunk 5. Training code must never read `data/test*`.
4. **Secrets** live only in the VM vault: `secret set NAME -` (stdin), `secret get NAME`, `secret ls`.
   Never print, log, commit or echo values. No `.env` with real values.
5. **Nothing public** (repo, HF model, write-up) without John's explicit yes. HF repos private.
6. **Tear down** anything that bills by the hour (Bedrock imported model, GPU job) right after it is used.
7. **Accounts and keys:** follow ~/.claude/CLAUDE.md. Create the keys you need yourself (agent-chrome via the
   agent-browser MCP, or a CLI's own browser sign-in), scope each one narrowly, and store it straight in the vault.
   Prefer CLIs/APIs for the build itself; use the browser for account tasks. At a password/2FA/CAPTCHA page:
   `notify "sign-in needed: <site>" "spec-distill"`, leave it open, wait.
8. Fictional data only. No real people, companies, or client material. The files in `reference/` are fictional demo calls: test-only.

## How to work
- Follow PLAN.md chunk by chunk; log each in PROGRESS.md; commit after each chunk; push to private GitHub when gh is authed.
- Verify facts (model names, prices, licences, API shapes) from official sources before relying on them; record in docs/VERIFY.md.
  Model names and prices in PLAN came from secondary sources and may be wrong.
- Use subagents for bulk grading and reading; keep the main context lean.
- One scorer for every model (`eval/score.py`); LLM judging uses a fixed rubric file and is run by Claude Code subagents
  (covered by the Max plan) — store every grade as JSON.
- Messages to John: short, phone-friendly. Only at the 3 checkpoints or when blocked.
- Aesthetic for charts/diagrams: near-black background, minimal, one glowing accent colour, uncluttered.

## Context
- Schema/prompt/checks copied read-only from call-to-spec into `reference/`. Keep output compatible with that schema
  so the student can be a drop-in extraction backend for call-to-spec.
- Audience: Boomi pre-sales hiring team. The story: "measured when a cheap model is enough", not "I made a model".
