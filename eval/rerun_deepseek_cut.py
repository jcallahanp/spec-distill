"""Re-run only the DeepSeek test calls that hit the 24,000-token limit, with a 40,000-token limit
(the limit used when DeepSeek wrote the training labels). Same prompt, one attempt, reasoning effort low, temperature 0.2.

  python -m eval.rerun_deepseek_cut [split=test]

Writes results/v3/raw/deepseek-v4.1-flash.low40k.<split>.api.jsonl: the finished 24k answers unchanged, plus the re-run ones.
Answers that finished under 24k would also finish under 40k, so the file is one valid run at the 40k limit.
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


def main(split="test"):
    src = ROOT / f"results/v3/raw/deepseek-v4.1-flash.low.{split}.api.jsonl"
    out = ROOT / f"results/v3/raw/deepseek-v4.1-flash.low40k.{split}.api.jsonl"
    old = [json.loads(l) for l in src.read_text().splitlines() if l.strip()]
    cut = {r["id"] for r in old if r["finish"] != "stop"}
    trs = dict(load_split(split))
    key = subprocess.run(["secret", "get", "OPENROUTER_API_KEY"], capture_output=True, text=True, check=True).stdout.strip()
    c = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key, timeout=1800)

    def one(i):
        budget.require(0.1)
        t0 = time.time()
        resp = c.chat.completions.create(
            model=MODEL, max_tokens=40000, temperature=0.2, response_format={"type": "json_object"},
            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": user(trs[i])}],
            extra_body={"usage": {"include": True}, "reasoning": {"effort": "low"}})
        u = resp.usage
        usd = float(getattr(u, "cost", None) or (u.model_extra or {}).get("cost") or 0.0)
        budget.log(usd, "openrouter", "deepseek-40k-rerun", f"{MODEL} {split} {i}", tokens_out=u.completion_tokens)
        r = {"id": i, "output": resp.choices[0].message.content or "", "latency_s": time.time() - t0, "usd": usd,
             "tokens_out": u.completion_tokens, "finish": resp.choices[0].finish_reason}
        print(i, r["finish"], r["tokens_out"], f"${usd:.4f}", flush=True)
        return r

    with cf.ThreadPoolExecutor(5) as ex:
        new = {r["id"]: r for r in ex.map(one, sorted(cut))}
    with out.open("w") as f:
        for r in old:
            f.write(json.dumps(new.get(r["id"], r)) + "\n")
    print("wrote", out, "rerun", len(new), "still cut", sum(r["finish"] != "stop" for r in new.values()))


if __name__ == "__main__":
    main(*sys.argv[1:])
