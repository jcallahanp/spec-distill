"""Run a Claude model on the test set (Anthropic API). Output rows for eval/score.py.

  python -m eval.run_claude <model> realtime <split> [limit]   one call at a time; measures latency
  python -m eval.run_claude <model> batch <split>              Message Batches (50% price); no latency
  split: test | adversarial

Output: results/v1/raw/<model>.<split>.<mode>.jsonl rows {id, output, latency_s, usd, tokens_in, tokens_out, stop_reason}
Settings: effort "high" for every Claude model, max_tokens 32000, no prefill, same prompt as everyone (eval/prompt.py).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import anthropic

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.prices import cost  # noqa: E402
from eval.prompt import SYSTEM, user  # noqa: E402
from scripts import budget  # noqa: E402

EFFORT = __import__("os").environ.get("EFFORT", "high")
MAX_TOKENS = 32000


def load_split(split):
    if split == "test":
        return [(r["id"], r["transcript"]) for r in map(json.loads, (ROOT / "data/test.jsonl").read_text().splitlines())]
    adv = ROOT / "data/test_adversarial"
    return [(p.stem, p.read_text()) for p in sorted(adv.glob("adv*.txt"))]


def client():
    if __import__("os").environ.get("ALLOW_ANTHROPIC_API_BILLING") != "yes-john-approved":
        raise SystemExit("Anthropic API billing is disabled (John, 2026-12-04). Use Max-plan Claude Code subagents.")
    key = subprocess.run(["secret", "get", "ANTHROPIC_API_KEY"], capture_output=True, text=True, check=True).stdout.strip()
    return anthropic.Anthropic(api_key=key, max_retries=4, timeout=900)


def params(model, transcript):
    return {"model": model, "max_tokens": MAX_TOKENS, "system": SYSTEM, "output_config": {"effort": EFFORT},
            "messages": [{"role": "user", "content": user(transcript)}]}


def text_of(msg):
    return "".join(b.text for b in msg.content if b.type == "text")


def realtime(model, split, limit=None):
    out = ROOT / f"results/v1/raw/{model}.{EFFORT}.{split}.realtime.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
    c = client()
    rows = [r for r in load_split(split) if r[0] not in done][: int(limit) if limit else None]
    for i, tr in rows:
        budget.require(0.8)
        t0 = time.time()
        with c.messages.stream(**params(model, tr)) as s:
            m = s.get_final_message()
        lat = time.time() - t0
        usd = cost(model, m.usage.input_tokens, m.usage.output_tokens)
        budget.log(usd, "anthropic", "chunk6-baseline", f"{model} {split} realtime {i}",
                   tokens_in=m.usage.input_tokens, tokens_out=m.usage.output_tokens)
        with out.open("a") as f:
            f.write(json.dumps({"id": i, "output": text_of(m), "latency_s": lat, "usd": usd, "tokens_in": m.usage.input_tokens,
                                "tokens_out": m.usage.output_tokens, "stop_reason": m.stop_reason}) + "\n")
        print(f"{model} {i} {lat:.1f}s ${usd:.4f} out={m.usage.output_tokens} {m.stop_reason}", flush=True)


def batch(model, split, est, batch_id=None):
    c = client()
    if batch_id:
        b = c.messages.batches.retrieve(batch_id)
    else:
        budget.require(float(est))
        rows = load_split(split)
        b = c.messages.batches.create(requests=[{"custom_id": i, "params": params(model, tr)} for i, tr in rows])
    print("batch", b.id, flush=True)
    while c.messages.batches.retrieve(b.id).processing_status != "ended":
        time.sleep(30)
    out = ROOT / f"results/v1/raw/{model}.{EFFORT}.{split}.batch.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    total = 0.0
    with out.open("w") as f:
        for r in c.messages.batches.results(b.id):
            if r.result.type != "succeeded":
                f.write(json.dumps({"id": r.custom_id, "output": "", "error": r.result.type, "usd": 0.0}) + "\n")
                continue
            m = r.result.message
            usd = cost(model, m.usage.input_tokens, m.usage.output_tokens, batch=True)
            total += usd
            f.write(json.dumps({"id": r.custom_id, "output": text_of(m), "usd": usd, "tokens_in": m.usage.input_tokens,
                                "tokens_out": m.usage.output_tokens, "stop_reason": m.stop_reason}) + "\n")
    budget.log(total, "anthropic", "chunk6-baseline", f"{model} {split} batch {b.id}")
    print(f"{model} {split} batch done ${total:.3f}")


if __name__ == "__main__":
    model, mode, split = sys.argv[1:4]
    if mode == "realtime":
        realtime(model, split, sys.argv[4] if len(sys.argv) > 4 else None)
    else:
        batch(model, split, sys.argv[4] if len(sys.argv) > 4 else 15, sys.argv[5] if len(sys.argv) > 5 else None)
