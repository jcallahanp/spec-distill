"""Benchmark DeepSeek V4.1 Flash (the teacher) as a model, like every other row.

  python -m eval.run_deepseek <split: test|adversarial> [workers=1]

Same prompt (eval/prompt.py), ONE attempt (no checker retry, no cache), reasoning effort low (as used for labels),
temperature 0.2. Sequential by default so latency is per-call wall-clock incl. network.
Output: results/v2/raw/deepseek-v4.1-flash.low.<split>.api.jsonl rows {id, output, latency_s, usd, tokens_out, finish}.
Caveat: test gold labels were written by this same model (different sample), so 'vs DeepSeek gold' is inflated
for this row; read the 'vs Fable gold' column.
"""
import concurrent.futures as cf
import json
import subprocess
import sys
import time
from pathlib import Path

from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.prompt import SYSTEM, user  # noqa: E402
from eval.run_claude import load_split  # noqa: E402
from scripts import budget  # noqa: E402

MODEL = "deepseek/deepseek-v4.1-flash-1017"


def main(split, workers=1):
    key = subprocess.run(["secret", "get", "OPENROUTER_API_KEY"], capture_output=True, text=True, check=True).stdout.strip()
    c = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key, timeout=900)
    out = ROOT / f"results/v2/raw/deepseek-v4.1-flash.low.{split}.api.jsonl"
    done = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
    rows = [r for r in load_split(split) if r[0] not in done]

    def one(r):
        i, tr = r
        budget.require(0.05)
        t0 = time.time()
        resp = c.chat.completions.create(
            model=MODEL, max_tokens=24000, temperature=0.2, response_format={"type": "json_object"},
            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": user(tr)}],
            extra_body={"usage": {"include": True}, "reasoning": {"effort": "low"}})
        lat = time.time() - t0
        u = resp.usage
        usd = float(getattr(u, "cost", None) or (u.model_extra or {}).get("cost") or 0.0)
        budget.log(usd, "openrouter", "chunk9-deepseek-baseline", f"{MODEL} {split} {i}",
                   tokens_in=u.prompt_tokens, tokens_out=u.completion_tokens)
        return {"id": i, "output": resp.choices[0].message.content or "", "latency_s": lat, "usd": usd,
                "tokens_out": u.completion_tokens, "finish": resp.choices[0].finish_reason}

    out.parent.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(int(workers)) as ex, out.open("a") as f:
        for res in ex.map(one, rows):
            f.write(json.dumps(res) + "\n")
            f.flush()
            print(res["id"], f"{res['latency_s']:.0f}s ${res['usd']:.4f} {res['finish']}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
