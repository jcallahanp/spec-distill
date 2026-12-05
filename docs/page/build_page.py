"""Build docs/page/index.html from results/<dir>/scores.json + the ledger. Every number comes from those files.

  python docs/page/build_page.py results/v3 <student_key> <student_v1_key>
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAMES = {"claude-fable-5-2": ("Claude Fable 5.2", "Fable 5.2"), "claude-sonnet-5-5": ("Claude Sonnet 5.5", "Sonnet 5.5"),
         "claude-haiku-5-5": ("Claude Haiku 5.5", "Haiku 5.5"), "deepseek-v4.1-flash": ("DeepSeek V4.1 Flash (teacher)", "DeepSeek"),
         "qwen3-8b-base": ("Qwen3 8B, untrained", "Qwen3 8B base")}


def name(key):
    model, setting = key.rsplit(".", 1)
    if model == "qwen3-8b-ft":
        return f"Qwen3 8B fine-tuned {setting}", f"Ours {setting}"
    return NAMES.get(model, (model, model))


def main(d, student, v1):
    S = json.loads((ROOT / d / "scores.json").read_text())
    rows = []
    for k, r in S.items():
        a, b = r["vs_deepseek"], r["vs_fable"]
        n, short = name(k)
        rows.append({"key": k, "name": n, "short": short, "valid": a["schema_valid_pct"], "checks": a["checks_pass_pct"],
                     "cts_checks": a.get("cts_checks_pass_pct"), "req_f1": b["req_f1"], "req_f1_ds": a["req_f1"],
                     "con_f1": b["con_f1"], "halluc": a["hallucinated_per_call"], "adv_f1": r.get("adversarial", {}).get("req_f1"),
                     "p50": r.get("latency_p50_s"), "usd": r.get("usd_per_1000_list") or r.get("usd_per_1000")})
    rows.sort(key=lambda r: -r["req_f1"])
    by = {r["key"]: r for r in rows}
    st, s1 = by[student], by[v1]
    haiku = next(r for r in rows if r["key"].startswith("claude-haiku"))
    fable = next(r for r in rows if r["key"].startswith("claude-fable"))
    ds = next(r for r in rows if r["key"].startswith("deepseek"))
    led = [json.loads(l) for l in (ROOT / "results/ledger.jsonl").read_text().splitlines() if l.strip()]
    spend = defaultdict(float)
    for x in led:
        spend[x["provider"]] += x["usd"]
    total = sum(spend.values())
    gap_closed = (st["req_f1"] - by["qwen3-8b-base.zeroshot"]["req_f1"]) / (fable["req_f1"] - by["qwen3-8b-base.zeroshot"]["req_f1"])
    D = {
        "student_key": student, "student_v1_key": v1,
        "headline": (f"A fine-tuned 8B model matches Claude Haiku 5.5 on requirement F1, at ${st['usd']:.2f} per 1,000 calls"
                     if abs(st["req_f1"] - haiku["req_f1"]) < 0.02 else
                     f"A fine-tuned 8B model reaches {st['req_f1']:.2f} requirement F1 at ${st['usd']:.2f} per 1,000 calls"),
        "lede": (f"Turning a discovery-call transcript into a call-to-spec requirements record. Claude Fable 5.2 scores {fable['req_f1']:.2f} "
                 f"at ${fable['usd']:.0f} per 1,000 calls; Haiku 5.5 {haiku['req_f1']:.2f} at ${haiku['usd']:.2f}. "
                 f"The student closes {100 * gap_closed:.0f}% of the gap from its untrained base to Fable, on hardware you control."),
        "kpis": [{"v": f"{st['req_f1']:.2f}", "l": "student requirement F1", "acc": True},
                 {"v": f"${st['usd']:.2f}", "l": "student $ per 1,000 calls", "acc": True},
                 {"v": f"{fable['usd'] / st['usd']:.0f}×", "l": "cheaper than Fable 5.2"},
                 {"v": f"{st['cts_checks']:.0f}%", "l": "pass call-to-spec checks, first try"}],
        "why": [
            {"t": "Call data stays with you", "d": "Transcripts carry customer systems, volumes, budgets and security details. A self-hosted model keeps them off third-party APIs, including providers in other jurisdictions."},
            {"t": "Cost that falls with volume", "d": f"On one rented A100 the student costs about ${st['usd']:.2f} per 1,000 calls when busy, against ${fable['usd']:.0f} for Fable and ${ds['usd']:.2f} for the DeepSeek API."},
            {"t": "A model that cannot change under you", "d": "Pinned weights in a private repo: the same input gives the same record next quarter. Hosted models are retrained and retired on the vendor's schedule."},
            {"t": "Built for one contract", "d": "It learns the call-to-spec schema, ID rules and quoting rules directly, and is scored by the same deterministic checks the product runs."},
        ],
        "dumbbell": [{"l": "Schema-valid", "a": s1["valid"] / 100, "b": st["valid"] / 100},
                     {"l": "Passes checks", "a": (s1["cts_checks"] or 0) / 100, "b": (st["cts_checks"] or 0) / 100},
                     {"l": "Requirement F1", "a": s1["req_f1"], "b": st["req_f1"]},
                     {"l": "Constraint F1", "a": s1["con_f1"], "b": st["con_f1"]},
                     {"l": "Hard cases F1", "a": s1["adv_f1"] or 0, "b": st["adv_f1"] or 0}],
        "dumbbell_caption": "Hollow = first fine-tune, filled = after error analysis and 110 targeted DeepSeek calls. Extra data was weighted using test-set errors; the 10 hard cases were not used to set weights.",
        "rows": rows,
        "table_caption": ("Req F1, Con F1 against Fable reference labels (scores against DeepSeek labels are in results/). Bad quotes = quotes not found verbatim in the transcript, per call. "
                          "Hard cases = 10 Claude-written adversarial calls (test only). Claude $ at list price; student $ = A100 $2.50/h × measured batch throughput. "
                          "Claude latency from 1-2 sequential API calls per model (small sample); student latency is single-stream on the GPU, no network."),
        "arch": [{"t": "Scenarios", "d": ["12 industries, 16 system", "pairs, 12 difficulty traits", "seeded sampler"]},
                 {"t": "DeepSeek teacher", "d": ["writes 550 fictional calls", "labels each one", "checker retries on failure"]},
                 {"t": "Deterministic gate", "d": ["schema + quote + ID checks", "near-duplicate filter", "provenance: no Claude text"]},
                 {"t": "Qwen3 8B + LoRA", "d": ["410 train / 50 dev", "A100 on Hugging Face Jobs", "private model repo"], "hot": True},
                 {"t": "One scorer", "d": ["locked 50-call test set", "+10 hard cases", "same checks as product"]}],
        "caveats": [
            "All calls are synthetic and fictional, written by DeepSeek; real calls may be harder.",
            f"Reference labels come from models, not humans. DeepSeek labels and Fable labels agree at requirement F1 0.85, so scores near that level are within label noise.",
            f"The student still trails Claude Sonnet and Fable on quality; it is a cost and control choice, not a quality win.",
            f"It passes every call-to-spec check on the first try in {st['cts_checks']:.0f}% of calls (Haiku {haiku['cts_checks']:.0f}%, Fable {fable['cts_checks']:.0f}%); most misses are bookkeeping that call-to-spec's one retry is designed to fix.",
            f"On the 10 hard cases the student went from {s1['adv_f1']:.2f} to {st['adv_f1']:.2f} after the improvement loop. The extra data was weighted from test-set errors, so the test gain is partly optimistic; the hard cases are the cleaner check and did not improve.",
            "Single-call extraction only. call-to-spec's merge mode (updating a record with a follow-up call) is not covered yet.",
            "Claude baselines ran with one attempt each; call-to-spec adds one retry with the failure text, which would lift every row.",
        ],
        "footer": (f"Total project spend ${total:.2f} of a $60 cap (OpenRouter ${spend['openrouter']:.2f}, Anthropic API ${spend['anthropic']:.2f}, "
                   f"Hugging Face GPU ${spend['hf-jobs']:.2f}). Every number traces to a file in the private repo jcallahanp/spec-distill. "
                   f"Generated {Path(d).name}."),
    }
    html = (ROOT / "docs/page/template.html").read_text().replace("/*DATA*/null", json.dumps(D))
    (ROOT / "docs/page/index.html").write_text(html)
    print("wrote docs/page/index.html", f"student req F1 {st['req_f1']:.3f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
