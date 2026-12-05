# Architecture

```mermaid
flowchart LR
  T[Taxonomy<br/>12 industries · 16 system pairs · 12 traits] --> S[Seeded scenario sampler]
  S --> DT[DeepSeek V4.1 Flash<br/>writes transcript]
  DT --> DL[DeepSeek labels<br/>call-to-spec prompt]
  DL --> G{Deterministic gate<br/>schema · verbatim quote · IDs · coverage}
  G -- fail: feedback, ≤3 tries --> DL
  G -- pass --> DD[Near-dup filter + provenance check<br/>no Claude-written text]
  DD --> SPLIT[300 train · 50 dev · 50 test locked]
  SPLIT --> TR[LoRA SFT Qwen3 8B<br/>HF Jobs A100]
  TR --> HF[(Private HF repos)]
  HF --> V[vLLM on HF Jobs]
  SPLIT -- test only --> SC[One scorer<br/>eval/score.py + call-to-spec checks]
  V --> SC
  C[Claude Fable · Sonnet · Haiku<br/>DeepSeek API] --> SC
  SC --> EA[Error analysis<br/>Claude subagent, Max plan] --> W[Oversample weights] --> S
```

The rendered version is in the results page (`docs/page/index.html`, screenshot `docs/results-page.png`).
