# 90-second demo script

**0:00 — The problem (15 s).** "After a discovery call, a pre-sales engineer turns 40 minutes of talk into a spec. call-to-spec does that with Claude: every requirement quotes the transcript, and code checks every quote. The question I asked: when is a cheap model enough, and what does it cost?"

**0:15 — The chart (20 s).** Open the results page. Point at the scatter: "Fable 5.2 is best at $410 per thousand calls. Sonnet $146. Haiku $12. Our fine-tuned 8B model sits next to Haiku on quality at $3.80, on hardware we control."

**0:35 — Why own it (15 s).** "Discovery calls hold customer systems, budgets, security details. A model you host keeps that data in-house, it can't change under you, and cost falls with volume."

**0:50 — How (20 s).** Architecture strip: "DeepSeek wrote 550 fictional calls and labelled them; deterministic checks rejected bad labels; no Claude text in training, by design. LoRA on Qwen3 8B, one hour on a rented A100. One scorer for every model, on a locked test set."

**1:10 — Honest limits (15 s).** "It still trails Sonnet and Fable, passes the full checks first try 44% of the time versus Haiku's 66%, and didn't improve on hard cases. So: first-pass extraction behind checks and review, not a replacement. Total cost under $40."

**1:25 — Close (5 s).** "Every number on this page comes from one script: make eval."
