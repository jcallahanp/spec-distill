# VERIFY — facts checked against official sources (2026-12-04)

Research done read-only by a Claude Code subagent. Model names and prices in PLAN came from secondary sources; this file supersedes them.

## Claude (benchmark, via Anthropic API)
| Fact | Value | Source |
|---|---|---|
| Model IDs | `claude-fable-5-2`, `claude-sonnet-5-5`, `claude-haiku-5-5` (live in `GET /v1/models` on our key, 2026-12-04) | Anthropic Models API |
| Price $/1M in/out | Fable 5.2 8/40 · Sonnet 5.5 2/10 · Haiku 5.5 0.10/0.50 (Haiku ≤100K prompt) | platform.claude.com pricing (claude-api skill, cached 2026-11-03) |
| Batch | 50% off | same |
| **Decision** | Use the **Anthropic API**, not Bedrock, for Claude. Key already in vault, all 3 models answer, no Bedrock model-access step, first-party prices. Bedrock still used for Ergo and CMI. | — |

## Teachers
| Fact | Value | Source |
|---|---|---|
| DeepSeek V4.1 Flash on OpenRouter | `deepseek/deepseek-v4.1-flash` $0.0503/$0.48; `deepseek/deepseek-v4.1-flash-1017` $0.02/$0.20 | https://openrouter.ai/api/v1/models |
| Kimi K3.1 Pro on OpenRouter | `moonshotai/kimi-k3.1-pro` $0.253/$8.80 | same |
| OpenRouter per-key limit | yes: `limit` (USD) + `limit_reset` | https://openrouter.ai/docs/api-reference/keys/create-api-key |
| DeepSeek terms | §4.2(3): outputs may be used for "training other models (such as model distillation)" | https://cdn.deepseek.com/policies/en-US/deepseek-open-platform-terms-of-service.html (eff. 2026-04-29) — re-check exact wording before quoting in write-up |
| DeepSeek V4.1 Flash weights | MIT | huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash |
| Kimi platform terms | No distillation clause. §3.2(5) bans developing "models… that have potential competitive possibilities with the Services without authorization". **Risk.** | https://platform.kimi.ai/docs/agreement/modeluse (upd. 2026-07-30) |
| Kimi K3.1-Pro weights licence | MIT-style; derivatives allowed; attribution only above 100M MAU / $20M/mo | https://huggingface.co/moonshotai/Kimi-K3.1-Pro/blob/main/LICENSE |
| OpenRouter terms | No training clause; output rights follow each model's terms (§5.1); no competing-OpenRouter service (§7) | https://openrouter.ai/terms (upd. 2026-08-31) |
| OpenRouter sign-up from droplet | **Blocked** in practice: "Sign-ups from this network aren't allowed" (Clerk 403), 2026-12-04 | observed |

## Student
| Fact | Value | Source |
|---|---|---|
| Qwen 3.5 9B / 4B | `Qwen/Qwen3.5-9B`, `Qwen/Qwen3.5-4B`; Apache-2.0; `model_type: qwen3_5`, arch `Qwen3_5ForConditionalGeneration` (multimodal wrapper) | HF API + config.json |
| Bedrock CMI supported archs | Mistral, Mixtral, Flan, Llama 2/3/3.1/3.2/3.3/Mllama, GPTBigCode, Qwen2/2.5/2-VL/2.5-VL, Qwen3 (`Qwen3ForCausalLM`, `Qwen3MoeForCausalLM`), GPT-OSS. **Qwen 3.5 not supported.** transformers 4.51.3; ctx < 128K; no batch | https://docs.aws.amazon.com/bedrock/latest/userguide/model-customization-import-model.html |
| CMI regions | eu-central-1, us-east-1, us-east-2, us-west-2 | same |
| CMI price | $0.05718 per Custom Model Unit-minute (us-east-1), 5-min windows with ≥1 call; storage $1.95/CMU-month; import free. 8B ≈ 2 CMU ≈ $0.157/min | https://aws.amazon.com/bedrock/pricing/ |
| Llama 3.1 8B Instruct | gated; Llama 3.1 licence; derivative name must start "Llama", show "Built with Llama" | https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE |

## Amazon Ergo
| Fact | Value | Source |
|---|---|---|
| Exists | Ergo-1.0, launched 2026-12-01; MoE 1.1T total / 55B active; 1M ctx; open weights `Amazon-FMR/Ergo` | https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html |
| IDs | `us.amazon.ergo-1.0` / `global.amazon.ergo-1.0` (cross-region inference profiles only) | same |
| Price | global $1.00/$3.00; US $1.10/$3.30 per 1M | same (pricing page extract did not show it; re-check) |

## Hugging Face
| Fact | Value | Source |
|---|---|---|
| Jobs | any account with positive credit balance; PRO not required; per-minute billing while Starting/Running; default timeout 30 min | https://huggingface.co/docs/hub/jobs-pricing |
| GPU $/h | t4-small 0.40, l4x1 0.80, a10g-small 1.00, a10g-large 1.50, l40sx1 1.80, a100-large 2.50, h200 5.00 | same |
| Private repos | free up to 100 GB (free account) | https://huggingface.co/docs/hub/storage-limits |

## Decisions (John, 2026-12-04)
- Labels: DeepSeek only for train/dev. Kimi dropped (terms §3.2(5) risk + cost). Fable 5.2 via Claude Code subagents labels ~100 calls for an agreement report only.
- Student: Qwen3 8B (`Qwen/Qwen3-8B`, `Qwen3ForCausalLM`, CMI-supported); stretch Qwen3 4B.
- Claude benchmark: Anthropic API.
- AWS dropped (John, 2026-12-04): account on free plan / registration incomplete, so no IAM, Ergo or Bedrock CMI. Student is served with vLLM inside an HF Job; latency there is GPU-local (no network hop) — noted as a caveat next to the API latencies. Qwen3 8B stays (no CMI constraint now, but switching back would cost nothing; keep it for stability).
- Claude baseline settings (2026-12-04): same prompt as all models (eval/prompt.py), no structured-output constraint, max_tokens 32000. Effort: Haiku 5.5 and Sonnet 5.5 `high`; Fable 5.2 `medium` (probe on s0001: high $0.82 / 19k out vs medium $0.53 / 12k out, same check pass and F1 ±0.05; cost of high on 60 calls would crowd out GPU budget). Quality/cost from Message Batches (50% price, reported $/1k at batch price AND list price); latency from 5 sequential real-time calls per model.
- GPU jobs: John approved up to $15 total on HF credit (2026-12-04), A100 $2.50/h.
- 2026-12-04: John: no Anthropic API billing; Claude via Max-plan Claude Code subagents only. Chunk 6 Claude baselines had already billed $17.49 via the API (kept). Claude latency = the 1-2 sequential API calls per model that ran before the stop, labelled as small samples.
