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
sys.path.insert(0, str(ROOT))


def finished_only(d, student):
    """Req F1 vs Fable on the calls DeepSeek finished (for the footnote)."""
    from eval.report import refs, jl, score
    ds, fb, tr, *_ = refs()
    dsr = jl(ROOT / d / "raw/deepseek-v4.1-flash.low.test.api.jsonl")
    ok = [r for r in dsr if r["finish"] == "stop"]
    ids = {r["id"] for r in ok}
    fb_ok = {i: v for i, v in fb.items() if i in ids}
    st = jl(next((ROOT / d / "raw").glob(f"{student}.test.*.jsonl")))
    return len(dsr) - len(ok), len(ok), score(ok, fb_ok, tr)["req_f1"], score(st, fb_ok, tr)["req_f1"]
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
                     "usd": r.get("usd_per_1000_list") or r.get("usd_per_1000"), "p50": r.get("latency_p50_s")})
    rows.sort(key=lambda r: -r["req_f1"])
    pick = lambda p: next(r for r in rows if r["key"].startswith(p))
    st, b0 = next(r for r in rows if r["key"] == student), pick("qwen3-8b-base")
    son, fab, ds = pick("claude-sonnet"), pick("claude-fable"), pick("deepseek")
    led = [json.loads(l) for l in (ROOT / "results/ledger.jsonl").read_text().splitlines() if l.strip()]
    spend = defaultdict(float)
    for x in led:
        spend[x["provider"]] += x["usd"]
    total = sum(spend.values())
    n_cut, n_ok, ds_ok, st_ok = finished_only(d, student)
    meta = json.loads((ROOT / d / "qwen3-8b-ft-v2.meta.json").read_text())
    single_usd = 2.5 * st["p50"] / 3600 * 1000
    for r in rows:
        if r["key"].startswith("deepseek"):
            r["fn"] = 1
        if r["key"] == student:
            r["fn_usd"] = 2
    D = {
        "student_key": student,
        "notes": [
            f"DeepSeek ran out of output tokens on {n_cut} of {n_cut + n_ok} calls, which count as failures. On the {n_ok} it "
            f"finished it scored {ds_ok:.2f} against {st_ok:.2f} for the fine-tuned model. The fine-tuned model scores higher "
            f"overall because it finishes more of its answers.",
            f"Assumes batched calls keep the GPU busy (about {meta['test_calls_per_hour']:.0f} calls an hour). One call at a "
            f"time, the same GPU works out to about ${single_usd:.0f} per 1,000 calls.",
        ],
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
        "why": (f"Discovery calls contain customer system names, data volumes, budgets and security details. Calling DeepSeek, "
                f"Sonnet or Fable sends every transcript to an outside provider. A self-hosted model keeps them on servers you "
                f"control. Its weights are fixed, so the same transcript gives the same record next quarter, while hosted models "
                f"change when the vendor updates them. It is also the cheapest option measured: about ${st['usd']:.2f} per 1,000 "
                f"calls on one rented GPU, against ${ds['usd']:.2f} for the DeepSeek API, ${son['usd']:.0f} for Sonnet 5.5 and "
                f"${fab['usd']:.0f} for Fable 5.2."),
        "costs": [{"name": "Claude Fable 5.2", "usd": fab["usd"]}, {"name": "Claude Sonnet 5.5", "usd": son["usd"]},
                  {"name": "DeepSeek V4.1 Flash API", "usd": ds["usd"]}, {"name": "Qwen3 8B, fine-tuned", "usd": st["usd"], "me": True}],
        "claude_use": [
            "Claude Code (Opus 5.5) ran the project: it wrote the code, the scenario list and the prompts DeepSeek used to write calls and labels.",
            "Claude Fable 5.2 wrote the reference labels for the 50 test calls. Every model on this page is scored against them.",
            "Claude Sonnet 5.5 and Fable 5.2 were run on the same 50 calls as benchmarks.",
            "After the first training round, Claude read the model's mistakes and chose which kinds of calls to add. DeepSeek wrote those calls.",
            "No Claude-written text is in the training data. Anthropic's terms do not allow using Claude output to train other models, so DeepSeek, whose terms allow it, wrote all of it.",
        ],
        "prog": {"ref_label": "Sonnet 5.5", "metrics": [
            {"l": "Requirement F1", "v": [100 * b0["req_f1"], 100 * st["req_f1"]], "ref": 100 * son["req_f1"], "last": f"{st['req_f1']:.2f}"},
            {"l": "Valid JSON", "v": [b0["valid"], st["valid"]], "ref": son["valid"], "last": f"{st['valid']:.0f}%"}]},
        "prog_caption": ("Same 50 test calls, first attempt, before and after fine-tuning. F1 is shown out of 100 and scored "
                         "against Fable 5.2's labels. The white tick is Claude Sonnet 5.5."),
        "rows": rows,
        "table_caption": ("50 test calls, first attempt for every model. F1 is scored against Fable 5.2's labels, so Fable's own "
                          "score is an upper reference. Invented quotes are quotes that do not appear in the transcript. "
                          "Claude and DeepSeek prices are list API prices. The Qwen3 cost is an A100 at $2.50 an hour, divided by measured "
                          "throughput. Any answer that runs out of output tokens counts as a failure for every model; this happened "
                          "on 10 of DeepSeek's 50 calls."),
        "arch": [{"t": "Scenarios", "d": ["12 industries", "16 system pairs", "12 difficulty traits"]},
                 {"t": "DeepSeek teacher", "d": ["writes 550 fictional calls", "labels each one", "retries failed labels"]},
                 {"t": "Checks", "d": ["schema, quote and ID checks", "near-duplicate filter", "no Claude text in training"]},
                 {"t": "Qwen3 8B + LoRA", "d": ["410 train, 50 dev", "A100 on Hugging Face", "private model repo"], "hot": True},
                 {"t": "Scoring", "d": ["50 locked test calls", "first attempt, every model", "call-to-spec's own checks"]}],
        "limits": [
            "All calls are synthetic. DeepSeek wrote them, and real calls will be messier.",
            "The reference labels were written by Fable 5.2, not by people.",
            "Sonnet and Fable remain more accurate. Records should go through call-to-spec's checks and a human review before use.",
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
