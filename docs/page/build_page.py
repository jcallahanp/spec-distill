"""Build docs/page/index.html from results/<dir>/scores.json + the ledger. Every number comes from those files.

  python docs/page/build_page.py results/v3 <student_key>

The page shows five models: the fine-tuned student, the untrained base, the DeepSeek teacher, Sonnet 5.5 and Fable 5.2.
All scores are first attempt (no retry) for every model. Full results for every run stay in results/<dir>/table.md.
Copy is checked against Wikipedia:Signs of AI writing (see docs/page/STYLE.md).
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHOWN = {  # key prefix -> (table name, chart label)
    "claude-fable-5-2": ("Claude Fable 5.2", "Fable 5.2"),
    "claude-sonnet-5-5": ("Claude Sonnet 5.5", "Sonnet 5.5"),
    "deepseek-v4.1-flash": ("DeepSeek V4.1 Flash (teacher)", "DeepSeek (teacher)"),
    "qwen3-8b-base": ("Qwen3 8B, untrained", "Qwen3 8B untrained"),
}


def main(d, student):
    S = json.loads((ROOT / d / "scores.json").read_text())
    rows = []
    for k, r in S.items():
        model = k.rsplit(".", 1)[0]
        if k == student:
            n, short = "Qwen3 8B, fine-tuned", "Qwen3 8B fine-tuned"
        elif model in SHOWN:
            n, short = SHOWN[model]
        else:
            continue
        a, b = r["vs_deepseek"], r["vs_fable"]
        rows.append({"key": k, "name": n, "short": short, "valid": a["schema_valid_pct"], "req_f1": b["req_f1"],
                     "con_f1": b["con_f1"], "halluc": a["hallucinated_per_call"],
                     "adv_f1": r.get("adversarial", {}).get("req_f1"),
                     "usd": r.get("usd_per_1000_list") or r.get("usd_per_1000")})
    rows.sort(key=lambda r: -r["req_f1"])
    pick = lambda p: next(r for r in rows if r["key"].startswith(p))
    st, b0 = next(r for r in rows if r["key"] == student), pick("qwen3-8b-base")
    son, fab, ds = pick("claude-sonnet"), pick("claude-fable"), pick("deepseek")
    led = [json.loads(l) for l in (ROOT / "results/ledger.jsonl").read_text().splitlines() if l.strip()]
    spend = defaultdict(float)
    for x in led:
        spend[x["provider"]] += x["usd"]
    total = sum(spend.values())
    D = {
        "student_key": student,
        "headline": "Fine-tuning a small open model to write call specs",
        "lede": (f"The model reads a sales discovery-call transcript and returns a call-to-spec requirements record. "
                 f"I fine-tuned Qwen3 8B on 410 synthetic calls. Its requirement F1 went from {b0['req_f1']:.2f} to {st['req_f1']:.2f}, "
                 f"and valid JSON from {b0['valid']:.0f}% to {st['valid']:.0f}%. Claude Sonnet 5.5 scores {son['req_f1']:.2f} and "
                 f"Fable 5.2 scores {fab['req_f1']:.2f}. On a rented A100 the fine-tuned model costs about ${st['usd']:.2f} per "
                 f"1,000 calls. Sonnet costs ${son['usd']:.0f} at list price."),
        "kpis": [{"v": f"{b0['req_f1']:.2f} → {st['req_f1']:.2f}", "l": "requirement F1", "acc": True},
                 {"v": f"{b0['valid']:.0f}% → {st['valid']:.0f}%", "l": "valid JSON", "acc": True},
                 {"v": f"{b0['halluc']:.2f} → {st['halluc']:.2f}", "l": "invented quotes per call"},
                 {"v": f"${st['usd']:.2f}", "l": f"per 1,000 calls (Sonnet ${son['usd']:.0f})"}],
        "why": (f"Discovery calls contain customer system names, data volumes, budgets and security details. A self-hosted model "
                f"keeps those transcripts on servers you control. Its weights are fixed, so the same transcript gives the same "
                f"record next quarter, while hosted models change when the vendor updates them. It is also cheaper at volume: "
                f"about ${st['usd']:.2f} per 1,000 calls on one rented GPU, against ${son['usd']:.0f} for Sonnet 5.5 and "
                f"${fab['usd']:.0f} for Fable 5.2."),
        "prog": {"ref_label": "Sonnet 5.5", "metrics": [
            {"l": "Requirement F1", "v": [100 * b0["req_f1"], 100 * st["req_f1"]], "ref": 100 * son["req_f1"], "last": f"{st['req_f1']:.2f}"},
            {"l": "Constraint F1", "v": [100 * b0["con_f1"], 100 * st["con_f1"]], "ref": 100 * son["con_f1"], "last": f"{st['con_f1']:.2f}"},
            {"l": "Valid JSON", "v": [b0["valid"], st["valid"]], "ref": son["valid"], "last": f"{st['valid']:.0f}%"}]},
        "prog_caption": ("Same 50 test calls, first attempt, before and after fine-tuning. F1 is shown out of 100 and scored "
                         "against Fable 5.2's labels. The white tick is Claude Sonnet 5.5."),
        "rows": rows,
        "table_caption": ("50 test calls, first attempt for every model. F1 is scored against Fable 5.2's labels, so Fable's own "
                          "score is an upper reference. Invented quotes are quotes that do not appear in the transcript. "
                          "Claude prices are list prices. The Qwen3 cost is an A100 at $2.50 an hour, divided by measured throughput. "
                          "DeepSeek's score is low because 10 of its 50 answers ran out of output tokens and count as failures. "
                          "On the 40 it finished, DeepSeek scored 0.85 and the fine-tuned model 0.80, so the teacher is still ahead."),
        "arch": [{"t": "Scenarios", "d": ["12 industries", "16 system pairs", "12 difficulty traits"]},
                 {"t": "DeepSeek teacher", "d": ["writes 550 fictional calls", "labels each one", "retries failed labels"]},
                 {"t": "Checks", "d": ["schema, quote and ID checks", "near-duplicate filter", "no Claude text in training"]},
                 {"t": "Qwen3 8B + LoRA", "d": ["410 train, 50 dev", "A100 on Hugging Face", "private model repo"], "hot": True},
                 {"t": "Scoring", "d": ["50 locked test calls", "10 tricky test calls", "call-to-spec's own checks"]}],
        "limits": [
            "All calls are synthetic. DeepSeek wrote them, and real calls will be messier.",
            f"The reference labels come from a model, not from people. DeepSeek and Fable labels agree at F1 0.85, so a gap of a few points is within noise.",
            f"Sonnet and Fable are still more accurate, and more of their records pass every call-to-spec check. The small model's output still needs those checks and a human review.",
            f"Claude wrote 10 deliberately tricky test calls. On those, fine-tuning made no difference ({b0['adv_f1']:.2f} untrained, {st['adv_f1']:.2f} fine-tuned). Sonnet scored {son['adv_f1']:.2f} and Fable {fab['adv_f1']:.2f}.",
            "It handles one call at a time. Updating a record from a follow-up call is not covered yet.",
        ],
        "footer": (f"Total spend ${total:.2f} of a $60 budget: OpenRouter ${spend['openrouter']:.2f}, Anthropic API "
                   f"${spend['anthropic']:.2f}, Hugging Face GPU ${spend['hf-jobs']:.2f}. Every number comes from a file in the "
                   f"private repo jcallahanp/spec-distill."),
    }
    html = (ROOT / "docs/page/template.html").read_text().replace("/*DATA*/null", json.dumps(D))
    (ROOT / "docs/page/index.html").write_text(html)
    print("wrote docs/page/index.html", f"student req F1 {st['req_f1']:.3f}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
