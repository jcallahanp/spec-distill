# Label agreement: DeepSeek V4.1 Flash vs Claude Fable 5.2 (100-call sample)

Fable labels are a measuring stick only: never used to select, filter or fix train/dev data.
Matching: eval/score.py (one-to-one, quote/timestamp/statement similarity ≥ 0.6). Reference = Fable.

Calls compared: 100 (missing: none)

| metric | value |
|---|---|
| DeepSeek label passes all checks | 100% |
| requirement F1 | 0.854 (P 0.799 / R 0.917) |
| constraint F1 | 0.683 (P 0.614 / R 0.770) |
| topic_coverage status agreement | 72% of 1000 topic cells |
| requirements per call: DeepSeek / Fable | 20.3 / 17.7 |

## Requirement F1 by difficulty trait
| trait | n | req F1 |
|---|---|---|
| vague_numbers | 30 | 0.836 |
| explicit_no | 26 | 0.843 |
| many_participants | 18 | 0.852 |
| nonnative_jargon | 15 | 0.853 |
| compliance_heavy | 23 | 0.857 |
| words_for_numbers | 27 | 0.861 |
| changed_mind | 21 | 0.863 |
| conflicting_speakers | 14 | 0.864 |
| phased_scope | 17 | 0.864 |
| small_talk_numbers | 27 | 0.865 |
| missing_topics | 24 | 0.866 |
| vendor_suggestion | 27 | 0.870 |
