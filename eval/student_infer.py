# /// script
# requires-python = ">=3.10"
# dependencies = ["vllm>=0.9", "huggingface_hub"]
# ///
"""Run the student (base or LoRA) with vLLM on an HF Jobs GPU. Inference only.

  python student_infer.py --model Qwen/Qwen3-8B [--adapter <hf repo>] --inputs /in --out /out/<run> --gpu-usd-h 2.5

Inputs dir: system.txt, test.jsonl and adversarial.jsonl (rows {id, transcript}).
Phase 1 (latency): 10 calls one at a time, wall-clock per call.
Phase 2 (throughput): all calls of each split as one batch; calls/hour -> $ per 1,000 calls at --gpu-usd-h.
Writes <out>/<split>.jsonl rows {id, output, latency_s|null, usd, tokens_out} and <out>/meta.json.
Thinking is off (enable_thinking=False) for base and fine-tuned alike; greedy decoding.
"""
import argparse
import json
import time
from pathlib import Path

from vllm import LLM, SamplingParams

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--adapter")
ap.add_argument("--inputs", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--gpu-usd-h", type=float, required=True)
ap.add_argument("--max-tokens", type=int, default=12000)
ap.add_argument("--wrap", default="train", choices=["train", "cts"], help="user-message wrapper: training format or call-to-spec engine format")
ap.add_argument("--retry", help="split name: generate only rows of <inputs>/<split>_retry.jsonl {id, transcript, feedback}")
a = ap.parse_args()

inp, out = Path(a.inputs), Path(a.out)
out.mkdir(parents=True, exist_ok=True)
system = (inp / "system.txt").read_text()
kw = dict(model=a.model, max_model_len=24576, gpu_memory_utilization=0.9, dtype="bfloat16")
lora = None
if a.adapter:
    from huggingface_hub import snapshot_download
    from vllm.lora.request import LoRARequest
    kw.update(enable_lora=True, max_lora_rank=64)
    lora = LoRARequest("student", 1, snapshot_download(a.adapter))
t_load = time.time()
llm = LLM(**kw)
load_s = time.time() - t_load
sp = SamplingParams(temperature=0.0, max_tokens=a.max_tokens)


def msgs(tr, feedback=None):
    u = ("Transcript (call 1):\n\n" + tr) if a.wrap == "train" else \
        f'<transcript call_number="1">\n{tr}\n</transcript>\n\nProduce the requirements record.'  # call-to-spec engine/src/extract.ts
    if feedback:  # mirrors call-to-spec's one retry (python/pipeline/extract.py user_message)
        u += "\n\nYour previous record failed these checks. Fix them:\n" + feedback
    return [{"role": "system", "content": system}, {"role": "user", "content": u}]


def gen(batch):
    return llm.chat([msgs(r["transcript"], r.get("feedback")) for r in batch], sp, lora_request=lora,
                    chat_template_kwargs={"enable_thinking": False}, use_tqdm=False)


if a.retry:
    meta = {"model": a.model, "retry": True, "gpu_usd_h": a.gpu_usd_h, "load_s": load_s}
    for split in a.retry.split(","):
        rows = [json.loads(l) for l in (inp / f"{split}_retry.jsonl").read_text().splitlines()]
        t0 = time.time()
        res = gen(rows)
        wall = time.time() - t0
        meta[f"{split}_retry_n"], meta[f"{split}_retry_wall_s"] = len(rows), wall
        with (out / f"{split}_retry.jsonl").open("w") as f:
            for r, o in zip(rows, res):
                f.write(json.dumps({"id": r["id"], "output": o.outputs[0].text, "usd": a.gpu_usd_h * wall / 3600 / len(rows),
                                    "tokens_out": len(o.outputs[0].token_ids), "finish": o.outputs[0].finish_reason}) + "\n")
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))
    raise SystemExit(0)
meta = {"model": a.model, "adapter": a.adapter, "wrap": a.wrap, "gpu_usd_h": a.gpu_usd_h, "load_s": load_s}
test = [json.loads(l) for l in (inp / "test.jsonl").read_text().splitlines()]
lat = {}
for r in test[:10]:
    t0 = time.time()
    gen([r])
    lat[r["id"]] = time.time() - t0
meta["latency_calls"] = len(lat)
for split in ("test", "adversarial"):
    rows = [json.loads(l) for l in (inp / f"{split}.jsonl").read_text().splitlines()]
    t0 = time.time()
    res = gen(rows)
    wall = time.time() - t0
    per_call_usd = a.gpu_usd_h * wall / 3600 / len(rows)
    meta[f"{split}_batch_wall_s"] = wall
    meta[f"{split}_calls_per_hour"] = 3600 * len(rows) / wall
    with (out / f"{split}.jsonl").open("w") as f:
        for r, o in zip(rows, res):
            f.write(json.dumps({"id": r["id"], "output": o.outputs[0].text, "latency_s": lat.get(r["id"]),
                                "usd": per_call_usd, "tokens_out": len(o.outputs[0].token_ids),
                                "finish": o.outputs[0].finish_reason}) + "\n")
(out / "meta.json").write_text(json.dumps(meta, indent=1))
print(json.dumps(meta, indent=1))
