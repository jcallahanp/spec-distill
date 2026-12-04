Read CLAUDE.md, GOAL.md and PLAN.md in this folder, then work through PLAN.md autonomously, chunk by chunk.
- Chunk 1 includes getting your own credentials (CLAUDE.md rule 7). Check `secret ls` first and reuse what exists
  (ANTHROPIC_API_KEY is there; decide Anthropic API vs Bedrock for the Claude benchmark and record why). Create what is missing:
  OpenRouter key with a $25 limit (DeepSeek + Kimi), Hugging Face fine-grained write token, AWS IAM user `spec-distill`
  limited to Bedrock + one S3 bucket, a $60 AWS Budget, Bedrock model access (Ergo; Claude models if you use Bedrock).
- Respect every hard rule in CLAUDE.md: no Claude-written content in train/dev data, the $60 cap, the locked test set, nothing public.
- Message John (notify) only at the 3 checkpoints or when truly blocked. Keep messages short; he reads them on his phone.
- Log every chunk in PROGRESS.md and commit after each chunk.
