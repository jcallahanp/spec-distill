"""Build the results table from raw model outputs, using eval/score.py only.

  python -m eval.report <version dir, e.g. results/v1>

Reads <dir>/raw/*.jsonl. File name: <model>.<setting>.<split>.<mode>.jsonl  (mode: batch|realtime|gpu).
For each model+setting: quality from the batch (or gpu) file; latency from realtime file (Claude) or gpu file.
Test quality is reported against two references: DeepSeek gold (data/test.jsonl) and Fable gold
(results/fable_sample/labels). Adversarial is scored against its Claude-written gold.
Writes <dir>/table.md and <dir>/scores.json.
"""
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.prices import PRICES  # noqa: E402
from eval.score import aggregate, parse, score_call  # noqa: E402


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def refs():
    test = {r["id"]: r for r in jl(ROOT / "data/test.jsonl")}
    ds = {i: r["label"] for i, r in test.items()}
    fb = {i: json.loads((ROOT / f"results/fable_sample/labels/{i}.json").read_text()) for i in test}
    tr = {i: r["transcript"] for i, r in test.items()}
    adv_dir = ROOT / "data/test_adversarial"
    adv_g = {p.stem: json.loads((adv_dir / f"{p.stem}.label.json").read_text()) for p in adv_dir.glob("adv*.txt")}
    adv_t = {p.stem: p.read_text() for p in adv_dir.glob("adv*.txt")}
    return ds, fb, tr, adv_g, adv_t


def score(rows, gold, tr):
    by = {r["id"]: r for r in rows}
    per = [score_call(gold[i], parse(by[i]) if i in by else None, tr[i]) for i in gold]
    return aggregate(per, [], [])


def main(d):
    d = ROOT / d
    ds, fb, tr, adv_g, adv_t = refs()
    files = defaultdict(dict)
    for p in sorted((d / "raw").glob("*.jsonl")):
        model, setting, split, mode = p.stem.rsplit(".", 3)
        files[(model, setting)][(split, mode)] = jl(p)
    out = {}
    for (model, setting), f in files.items():
        q = f.get(("test", "batch")) or f.get(("test", "gpu")) or f.get(("test", "api"))
        if not q:
            continue
        r = {"model": model, "setting": setting, "n_test": len(q)}
        r["vs_deepseek"] = score(q, ds, tr)
        r["vs_fable"] = score(q, fb, tr)
        adv = f.get(("adversarial", "batch")) or f.get(("adversarial", "gpu")) or f.get(("adversarial", "api"))
        if adv:
            r["adversarial"] = score(adv, adv_g, adv_t)
        lat_rows = f.get(("test", "realtime")) or [x for x in q if x.get("latency_s") is not None]
        lat = sorted(x["latency_s"] for x in lat_rows if x.get("latency_s") is not None)
        if lat:
            r["latency_n"], r["latency_p50_s"] = len(lat), st.median(lat)
            r["latency_p95_s"] = lat[min(len(lat) - 1, int(round(0.95 * (len(lat) - 1))))]
        usd = [x["usd"] for x in q if x.get("usd") is not None]
        r["usd_per_1000"] = 1000 * sum(usd) / len(usd) if usd else None
        if model in PRICES and f.get(("test", "batch")):
            r["usd_per_1000_list"] = 2 * r["usd_per_1000"]  # batch is 50% of list
        r["truncated"] = sum(1 for x in q if x.get("stop_reason") == "max_tokens" or x.get("finish") == "length")
        out[f"{model}.{setting}"] = r
    (d / "scores.json").write_text(json.dumps(out, indent=1))

    def fmt(x, p=3):
        return "—" if x is None else f"{x:.{p}f}"
    L = [f"# Results ({d.name}) — test set n=50 (+10 adversarial)", "",
         "All numbers from `eval/score.py`. Quality vs two references: DeepSeek gold (the student's teacher) / Fable gold.", "",
         "| model | schema-valid % | checks pass % (ours / call-to-spec) | req F1 (DS / Fable) | con F1 (DS / Fable) | halluc./call | adv. req F1 | p50 / p95 s | $ / 1k calls |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, r in sorted(out.items(), key=lambda kv: -kv[1]["vs_fable"]["req_f1"]):
        a, b = r["vs_deepseek"], r["vs_fable"]
        cost = fmt(r["usd_per_1000"], 2) + (f" (list {r['usd_per_1000_list']:.2f})" if r.get("usd_per_1000_list") else "")
        L.append(f"| {r['model']} ({r['setting']}) | {a['schema_valid_pct']:.0f} | {a['checks_pass_pct']:.0f} / {fmt(a.get('cts_checks_pass_pct'), 0)} | "
                 f"{fmt(a['req_f1'])} / {fmt(b['req_f1'])} | {fmt(a['con_f1'])} / {fmt(b['con_f1'])} | "
                 f"{a['hallucinated_per_call']:.2f} | {fmt(r.get('adversarial', {}).get('req_f1'))} | "
                 f"{fmt(r.get('latency_p50_s'), 0)} / {fmt(r.get('latency_p95_s'), 0)} (n={r.get('latency_n', 0)}) | {cost} |")
    L += ["", "Notes: Claude $ at Message Batches price (list = 2x). Student $ = GPU $/h x measured batch throughput.",
          "Claude latency = sequential API calls incl. network; student latency = single-stream on the GPU, no network."]
    (d / "table.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results/v1")
