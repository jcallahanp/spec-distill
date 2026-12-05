# Cost report (2026-12-05)

**Total $37.59 of the $60 cap.** Source: `results/ledger.jsonl` (one row per paid call or job).

| provider | $ |
|---|---|
| anthropic | 17.49 |
| openrouter | 11.52 |
| hf-jobs | 8.58 |

| provider | step | $ |
|---|---|---|
| anthropic | chunk6-baseline | 17.49 |
| openrouter | chunk4-labels | 9.05 |
| hf-jobs | chunk9-train | 3.55 |
| hf-jobs | chunk7-train | 2.10 |
| openrouter | chunk3-transcripts | 1.92 |
| hf-jobs | chunk8-eval | 1.13 |
| hf-jobs | chunk6-baseline | 0.97 |
| hf-jobs | chunk9-eval | 0.83 |
| openrouter | chunk9-deepseek-baseline | 0.54 |

Notes:
- Anthropic API $17.49: chunk 6 Claude baselines, billed before John's rule (no API billing; Max-plan subagents only). API code paths are now disabled.
- Claude Code subagents (Fable agreement labels, adversarial test cases, error analysis) ran on the Max plan: $0 billed.
- Hugging Face GPU = A100 running seconds × $2.50/h from `hf jobs inspect` (6 jobs incl. one failed launch).

## Teardown (verified 2026-12-05)
- `hf jobs ps`: no running jobs. No Inference Endpoints created. No AWS resources (AWS dropped).
- Left in place (no hourly billing): private model repos (~33 GB, within free private storage), private bucket `spec-distill-runs` (4 MB), private GitHub repo.
- OpenRouter key `spec-distill` remains ($25 limit); revoke if no further generation is planned.
