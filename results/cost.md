# Cost report (2026-12-05)

**Total $39.97 of the $60 cap.** Source: `results/ledger.jsonl` (one row per paid call or job).

| provider | $ |
|---|---|
| anthropic | 17.49 |
| openrouter | 11.52 |
| hf-jobs | 10.96 |

| provider | step | $ |
|---|---|---|
| anthropic | chunk6-baseline | 17.49 |
| openrouter | chunk4-labels | 9.05 |
| hf-jobs | chunk9-train | 3.55 |
| hf-jobs | chunk7-train | 2.10 |
| openrouter | chunk3-transcripts | 1.92 |
| hf-jobs | serve-for-cts-eval | 1.20 |
| hf-jobs | chunk8-eval | 1.13 |
| hf-jobs | chunk6-baseline | 0.97 |
| hf-jobs | format-test | 0.84 |
| hf-jobs | chunk9-eval | 0.83 |
| openrouter | chunk9-deepseek-baseline | 0.54 |
| hf-jobs | chunk9-retry | 0.34 |
| anthropic | chunk1-smoke | 0.00 |
| openrouter | chunk1-smoke | 0.00 |

Notes:
- **Anthropic API, $17.49:** the chunk 6 Claude baselines, billed before John's rule against API billing. The API code paths are now disabled.
- **Claude Code subagents, $0:** Fable agreement labels, adversarial test cases and error analysis ran on the Max plan.
- **Hugging Face GPU:** running time × hourly price. A100 jobs are $2.50/h. The call-to-spec serving job ran on an L40S at $1.80/h.

## Teardown (verified 2026-12-05)
- **No billing left:** `hf jobs ps` shows no running jobs. The managed Inference Endpoint (paused, never served) was deleted. There are no AWS resources.
- **Public:** GitHub repo, GitHub Pages site, and the v2 model repos (`-merged-v2`, `-lora-v2`). The v1 model repos and the `spec-distill-runs` bucket stay private.
- **To do (John):**
  - revoke the OpenRouter key `spec-distill`
  - replace the full-access HF token `HF_ENDPOINTS_TOKEN` with a narrow one, or delete it
