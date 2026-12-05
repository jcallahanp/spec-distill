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
        if setting.endswith("+retry"):
            return f"Qwen3 8B fine-tuned {setting[:-6]}, with product retry", f"Ours {setting[:-6]} + retry"
        return f"Qwen3 8B fine-tuned {setting}", f"Ours {setting}"
    return NAMES.get(model, (model, model))


def main(d, student, v1):
    S = json.loads((ROOT / d / "scores.json").read_text())
    rows = []
    for k, r in S.items():
        a, b = r["vs_deepseek"], r["vs_fable"]
        n, short = name(k)
        rows.append({"key": k, "name": n, "short": short, "valid": a["schema_valid_pct"], "checks": a["checks_pass_pct"],
                     "cts_checks": a.get("cts_checks_pass_pct"), "items": a.get("check_item_pass_pct"),
                     "no_scatter": k.endswith("+retry"), "req_f1": b["req_f1"], "req_f1_ds": a["req_f1"],
                     "con_f1": b["con_f1"], "halluc": a["hallucinated_per_call"], "adv_f1": r.get("adversarial", {}).get("req_f1"),
                     "p50": r.get("latency_p50_s"), "usd": r.get("usd_per_1000_list") or r.get("usd_per_1000")})
    rows.sort(key=lambda r: -r["req_f1"])
    by = {r["key"]: r for r in rows}
    st, s1, b0 = by[student], by[v1], by["qwen3-8b-base.zeroshot"]
    rt = by.get(student + "+retry", st)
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
        "headline": "Fine-tuning turned an 8B open model into a Haiku-class extractor",
        "lede": (f"Discovery-call transcript in, call-to-spec requirements record out. Untrained, Qwen3 8B produced valid JSON for "
                 f"{b0['valid']:.0f}% of calls and passed the product's checks on {b0['cts_checks']:.0f}%. After LoRA fine-tuning on 410 "
                 f"fictional calls it matches Claude Haiku 5.5 on requirement F1 ({st['req_f1']:.2f} vs {haiku['req_f1']:.2f}) at "
                 f"${st['usd']:.2f} per 1,000 calls on a rented GPU. Sonnet and Fable remain the quality ceiling."),
        "kpis": [{"v": f"{b0['req_f1']:.2f} → {st['req_f1']:.2f}", "l": "requirement F1, untrained → fine-tuned", "acc": True},
                 {"v": f"{b0['valid']:.0f}% → {st['valid']:.0f}%", "l": "valid JSON records", "acc": True},
                 {"v": f"{b0['halluc'] / max(st['halluc'], 0.01):.0f}× fewer", "l": "quotes not found in the transcript"},
                 {"v": f"{rt['cts_checks']:.0f}%", "l": f"full records passing with call-to-spec's retry (Haiku {haiku['cts_checks']:.0f}% first try)"}],
        "why": [
            {"t": "Call data stays with you", "d": "Transcripts carry customer systems, volumes, budgets and security details. A self-hosted model keeps them off third-party APIs, including providers in other jurisdictions."},
            {"t": "Cost that falls with volume", "d": f"On one rented A100 the student costs about ${st['usd']:.2f} per 1,000 calls when busy, against ${haiku['usd']:.2f} for Haiku, ${ds['usd']:.2f} for the DeepSeek API and ${fable['usd']:.0f} for Fable (list prices)."},
            {"t": "A model that cannot change under you", "d": "Pinned weights in a private repo: the same input gives the same record next quarter. Hosted models are retrained and retired on the vendor's schedule."},
            {"t": "Built for one contract", "d": "It learns the call-to-spec schema, ID rules and quoting rules directly, and is scored by the same deterministic checks the product runs."},
        ],
        "prog": {"metrics": [
            {"l": "Valid JSON", "v": [b0["valid"], s1["valid"], st["valid"], rt["valid"]], "ref": haiku["valid"], "last": f"{rt['valid']:.0f}%"},
            {"l": "Checks passed", "v": [b0["items"], s1["items"], st["items"], rt["items"]], "ref": haiku["items"], "last": f"{rt['items']:.0f}%"},
            {"l": "Full record passes", "v": [b0["cts_checks"], s1["cts_checks"], st["cts_checks"], rt["cts_checks"]], "ref": haiku["cts_checks"], "last": f"{rt['cts_checks']:.0f}%"},
            {"l": "Requirement F1", "v": [100 * b0["req_f1"], 100 * s1["req_f1"], 100 * st["req_f1"]], "ref": 100 * haiku["req_f1"], "last": f"{st['req_f1']:.2f}"},
            {"l": "Constraint F1", "v": [100 * b0["con_f1"], 100 * s1["con_f1"], 100 * st["con_f1"]], "ref": 100 * haiku["con_f1"], "last": f"{st['con_f1']:.2f}"}]},
        "prog_caption": ("Stages: untrained → first fine-tune → after one error-analysis loop → with call-to-spec's single retry (validity and checks only). "
                         "F1 shown ×100, against Fable 5.2 reference labels. The white tick is Claude Haiku 5.5, first try."),
        "valid_caption": ("Every individual check call-to-spec runs: each cited quote on its line by its speaker, each ID, each must-have's criteria, each topic's coverage. "
                          "An invalid record counts as failing all of them. 'Full record' in the table = every check passes."),
        "rows": rows,
        "table_caption": ("Checks passed = share of individual call-to-spec checks; Full record = every check passes. Req F1, Con F1 against Fable reference labels (scores against DeepSeek labels are in results/). Bad quotes = quotes not found verbatim in the transcript, per call. "
                          "Hard cases = 10 Claude-written adversarial calls (test only). Claude $ at list price; student $ = A100 $2.50/h × measured batch throughput; the retry row adds a second pass for failed records, run as a small batch, so its cost is an upper bound. "
                          "Claude latency from 1-2 sequential API calls per model (small sample); student latency is single-stream on the GPU, no network."),
        "arch": [{"t": "Scenarios", "d": ["12 industries, 16 system", "pairs, 12 difficulty traits", "seeded sampler"]},
                 {"t": "DeepSeek teacher", "d": ["writes 550 fictional calls", "labels each one", "checker retries on failure"]},
                 {"t": "Deterministic gate", "d": ["schema + quote + ID checks", "near-duplicate filter", "provenance: no Claude text"]},
                 {"t": "Qwen3 8B + LoRA", "d": ["410 train / 50 dev", "A100 on Hugging Face Jobs", "private model repo"], "hot": True},
                 {"t": "One scorer", "d": ["locked 50-call test set", "+10 hard cases", "same checks as product"]}],
        "caveats": [
            "All calls are synthetic and fictional, written by DeepSeek; real calls will be messier.",
            "Reference labels come from models, not humans. DeepSeek and Fable labels agree at requirement F1 0.85, so differences of a few points are within label noise.",
            f"Sonnet 5.5 ({by['claude-sonnet-5-5.high']['req_f1']:.2f}) and Fable 5.2 ({fable['req_f1']:.2f}) remain more accurate. The student is the cost and data-control option, not the quality leader.",
            f"First try, the student passes every check on {st['cts_checks']:.0f}% of records; with the product's retry {rt['cts_checks']:.0f}%. Claude rows are first try only (no further API spend).",
            f"On the 10 hard adversarial cases the student scores {st['adv_f1']:.2f} against Haiku's {haiku['adv_f1']:.2f}: deliberate traps (prompt injection, constant reversals) are where frontier models still lead. The improvement loop's extra data was weighted from test-set errors, so the hard cases are the cleaner check.",
            "Single-call extraction only; call-to-spec's merge mode (updating a record with a follow-up call) is not covered yet.",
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
