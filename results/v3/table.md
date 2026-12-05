# Results (v3) — test set n=50 (+10 adversarial)

All numbers from `eval/score.py`. Quality vs two references: DeepSeek gold (the student's teacher) / Fable gold.

| model | schema-valid % | checks pass % (ours / call-to-spec) | req F1 (DS / Fable) | con F1 (DS / Fable) | halluc./call | adv. req F1 | p50 / p95 s | $ / 1k calls |
|---|---|---|---|---|---|---|---|---|
| claude-fable-5-2 (medium) | 100 | 98 / 98 | 0.869 / 0.892 | 0.696 / 0.765 | 0.00 | 0.918 | 96 / 96 (n=1) | 205.15 (list 410.29) |
| claude-sonnet-5-5 (high) | 98 | 94 / 94 | 0.867 / 0.864 | 0.694 / 0.719 | 0.00 | 0.906 | 90 / 90 (n=1) | 72.79 (list 145.59) |
| deepseek-v4.1-flash (low40k) | 94 | 70 / 70 | 0.856 / 0.826 | 0.718 / 0.676 | 0.02 | — | 69 / 144 (n=50) | 9.74 |
| qwen3-8b-ft (v2) | 92 | 50 / 44 | 0.812 / 0.797 | 0.624 / 0.619 | 0.06 | 0.792 | 51 / 144 (n=10) | 3.80 |
| qwen3-8b-ft (v2+retry) | 94 | 76 / 72 | 0.802 / 0.794 | 0.631 / 0.611 | 0.04 | 0.791 | 53 / 53 (n=1) | 6.90 |
| claude-haiku-5-5 (high) | 86 | 68 / 66 | 0.792 / 0.791 | 0.573 / 0.578 | 0.00 | 0.906 | 105 / 118 (n=2) | 6.20 (list 12.40) |
| deepseek-v4.1-flash (low) | 78 | 56 / 56 | 0.753 / 0.741 | 0.609 / 0.595 | 0.02 | 0.850 | 79 / 144 (n=50) | 9.62 |
| qwen3-8b-ft (v1) | 72 | 32 / 28 | 0.701 / 0.703 | 0.518 / 0.486 | 0.14 | 0.826 | 93 / 145 (n=10) | 4.73 |
| qwen3-8b-base (zeroshot) | 56 | 2 / 2 | 0.557 / 0.586 | 0.384 / 0.435 | 0.96 | 0.796 | 48 / 145 (n=10) | 4.67 |

Notes: Claude $ at Message Batches price (list = 2x). Student $ = GPU $/h x measured batch throughput.
Claude latency = sequential API calls incl. network; student latency = single-stream on the GPU, no network.
