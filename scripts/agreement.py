"""Chunk 4 agreement report: DeepSeek labels vs Fable 5.2 labels on the 100-call sample.

Report only (results/label-agreement.md). Nothing here feeds back into train/dev selection.
Uses eval/score.py with Fable as reference and DeepSeek as prediction (F1 is symmetric; P/R swap).
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.score import aggregate, score_call  # noqa: E402


def main():
    ids = (ROOT / "results/fable_sample/ids.txt").read_text().split()
    tr = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "data/raw/transcripts.jsonl").read_text().splitlines()}
    ds = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "data/raw/labels.jsonl").read_text().splitlines()}
    per, by_trait, cov_agree, cov_n, missing = {}, defaultdict(list), 0, 0, []
    for i in ids:
        fp = ROOT / f"results/fable_sample/labels/{i}.json"
        if i not in ds or not fp.exists():
            missing.append(i)
            continue
        fable = json.loads(fp.read_text())
        d = ds[i]["label"] if not ds[i]["check_fails"] else None
        c = score_call(fable, d, tr[i]["transcript"])
        per[i] = c
        for t in tr[i]["scenario"]["traits"]:
            by_trait[t].append(c)
        if d:
            for k, v in fable["topic_coverage"].items():
                cov_n += 1
                cov_agree += v["status"] == d["topic_coverage"][k]["status"]
    agg = aggregate(list(per.values()), [], [])
    L = ["# Label agreement: DeepSeek V4.1 Flash vs Claude Fable 5.2 (100-call sample)", "",
         "Fable labels are a measuring stick only: never used to select, filter or fix train/dev data.",
         "Matching: eval/score.py (one-to-one, quote/timestamp/statement similarity ≥ 0.6). Reference = Fable.", "",
         f"Calls compared: {len(per)} (missing: {missing or 'none'})", "",
         "| metric | value |", "|---|---|",
         f"| DeepSeek label passes all checks | {agg['checks_pass_pct']:.0f}% |",
         f"| requirement F1 | {agg['req_f1']:.3f} (P {agg['req_precision']:.3f} / R {agg['req_recall']:.3f}) |",
         f"| constraint F1 | {agg['con_f1']:.3f} (P {agg['con_precision']:.3f} / R {agg['con_recall']:.3f}) |",
         f"| topic_coverage status agreement | {100 * cov_agree / max(1, cov_n):.0f}% of {cov_n} topic cells |",
         f"| requirements per call: DeepSeek / Fable | {sum(c['req_np'] for c in per.values()) / len(per):.1f} / {sum(c['req_ng'] for c in per.values()) / len(per):.1f} |",
         "", "## Requirement F1 by difficulty trait", "| trait | n | req F1 |", "|---|---|---|"]
    for t, cs in sorted(by_trait.items(), key=lambda kv: aggregate(kv[1], [], [])["req_f1"]):
        L.append(f"| {t} | {len(cs)} | {aggregate(cs, [], [])['req_f1']:.3f} |")
    (ROOT / "results/label-agreement.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
