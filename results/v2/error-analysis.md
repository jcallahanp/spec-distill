# Error analysis — qwen3-8b-ft v1, test n=50

Analysis by Claude; no training data touched. Slices are small: differences under ~0.08 are noise.

## 1. Failure categories (16/50 calls fully clean)

| category | calls | instances | note |
|---|---|---|---|
| Loop until 12k cap (unparseable) | 9 | 9 | all loops, none "just long" |
| topic_coverage partial/missing without open question | 16 | 19 | 12 partial, 7 missing; error_handling 5, latency_sla 4, success_criteria 3 |
| Quote slips (3 not verbatim, 2 too short) | 4 | 5 | |
| ID / field slips (`R-DUP-n`, missing `topic`, unknown req id) | 3 | 4 | |
| Enum slip | 4 | 11 | requirement topic `timeline` (2 calls); constraint category `success_criteria`, `scope` |
| Extra requirements (41 parsed calls) | - | 189 | precision 0.78; same quote split into several reqs in 28 calls |
| Missed requirements (41 parsed calls) | - | 143 | recall 0.82; 7 calls under 0.70 |
| Extra constraints | - | 109 | constraint precision 0.51 |

Loops: the model finishes a list correctly, then repeats items with rising IDs instead of closing the array.
4 loop in `requirements`, 2 in `constraints`, 3 in `open_questions` (up to Q-158). Longest legitimate output is 9.2k tokens,
so raising the cap does not help. Loops occur only when gold has >15 requirements (9/37 vs 0/13) and gold labels are ~22% longer.

## 2. Requirement recall / precision by slice

R_all: loops count as zero. R, P: parsed calls only.

| slice | n | loops | R_all | R | P |
|---|---|---|---|---|---|
| ALL | 50 | 9 | 0.64 | 0.82 | 0.78 |
| changed_mind | 15 | 1 | 0.79 | 0.86 | 0.77 |
| compliance_heavy | 9 | 1 | 0.66 | 0.78 | 0.80 |
| conflicting_speakers | 5 | 1 | 0.67 | 0.86 | 0.70 |
| explicit_no | 16 | 3 | 0.61 | 0.85 | 0.75 |
| many_participants | 8 | 2 | 0.56 | 0.81 | 0.75 |
| missing_topics | 9 | 1 | 0.63 | 0.81 | 0.76 |
| nonnative_jargon | 8 | 2 | 0.65 | 0.87 | 0.78 |
| phased_scope | 9 | 3 | 0.54 | 0.81 | 0.83 |
| small_talk_numbers | 14 | 2 | 0.73 | 0.90 | 0.71 |
| vague_numbers | 17 | 1 | 0.75 | 0.79 | 0.78 |
| vendor_suggestion | 14 | 1 | 0.74 | 0.79 | 0.76 |
| words_for_numbers | 14 | 2 | 0.65 | 0.81 | 0.78 |
| short | 20 | 1 | 0.78 | 0.84 | 0.80 |
| medium | 20 | 5 | 0.57 | 0.78 | 0.80 |
| long | 10 | 3 | 0.58 | 0.85 | 0.70 |
| clean | 16 | 1 | 0.78 | 0.83 | 0.77 |
| natural | 25 | 5 | 0.61 | 0.82 | 0.80 |
| messy | 9 | 3 | 0.42 | 0.80 | 0.69 |

Weakest slices:
1. **messy** — R_all 0.42, 3/9 loops, lowest precision.
2. **medium and long calls** — R_all 0.57 / 0.58, 8 of the 9 loops.
3. **phased_scope** (0.54) and **many_participants** (0.56) — content-dense, long labels.
4. Parsed-only: **compliance_heavy** (R 0.78, constraint precision 0.39), vague_numbers and vendor_suggestion (R 0.79).

## 3. Plan for one retrain

- **+100 DeepSeek scenarios**, same prompts and labeler, weights in `oversample.json`: medium/long 90%, messy 45%,
  traits tilted to phased_scope, many_participants, missing_topics, then compliance_heavy, explicit_no, vague_numbers, vendor_suggestion.
- **Hyperparameters:** 3 epochs instead of 2 (dev loss was still falling at every eval).
- **Format, mechanical only:** one canonical key order (train has two: 207 with `topic_coverage` before `conflicts`, 93 after);
  compact JSON separators to shorten sequences.
- **Inference:** keep max_tokens 12000. Try a loop stop (halt on a repeated statement), reported separately.
  A repetition penalty may damage verbatim quotes.
- **Caveat:** these weights were chosen from test errors, so v2's test score is slightly optimistic. Disclose it;
  the adversarial set is the cleaner comparison.
