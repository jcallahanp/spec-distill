# Integration with call-to-spec (for later; from the call-to-spec session, 2026-12-04)

The student would replace Claude only in call-to-spec's extraction step (checks, merge, review, Boomi unchanged).
Contract lives in ~/projects/call-to-spec-oss:
- Output: schema/requirements.schema.json (v2). Prompt: prompts/extract.md, plus MERGE MODE (previous record + new call).
- Pass/fail: engine/src/checks.ts (mirror python/pipeline/checks.py). Stricter than our copy in eval/checks.py:
  the quote must be on the cited line, by the cited speaker, at that timestamp. One retry with the failure text.
- Eval set there: samples/staged-call-01..03.txt + fixtures/*.json (fictional). Targets: checks pass-rate first try
  and after one retry; same requirement set over repeated runs.
- Their side: model switch in engine/src/extract.ts (Claude or an OpenAI-compatible endpoint serving the student).
- When a candidate exists: message the call-to-spec session; it runs the checks via Max plan or our endpoint, never an API key.

Gaps to close on our side before handing over:
- Known gap (v1): training data is single-call only; MERGE MODE not covered. call-to-spec will route merges to Claude
  and single-call extraction to the student until merges are covered.
- Done: eval/score.py imports their python/pipeline/checks.py read-only as an extra column (`cts_checks_pass_pct`,
  commit recorded). Our frozen copy stays the primary column so v1 baselines and training retries remain comparable.
