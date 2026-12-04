"""Chunk 9: turn the targeted extra DeepSeek calls into data/train_extra.jsonl.

Keeps a call only if its transcript passes format checks, its DeepSeek label passes every deterministic check,
and it is not a near-duplicate (MinHash Jaccard >= 0.5) of ANY existing call (train/dev/test/spare) or another extra.
Selection uses only deterministic checks on DeepSeek output: no Claude involvement.
Reading test transcripts here is only to prevent test contamination (dedup), never for training.
"""
import json
import sys
from pathlib import Path

from datasketch import MinHashLSH

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.data_checks import minhash, shingles  # noqa: E402
from scripts.teacher import transcript_problems  # noqa: E402


def jl(p):
    return [json.loads(l) for l in (ROOT / p).read_text().splitlines() if l.strip()]


def main():
    tr = {r["id"]: r for r in jl("data/raw/transcripts_extra.jsonl")}
    lab = {r["id"]: r for r in jl("data/raw/labels_extra.jsonl")}
    lsh = MinHashLSH(threshold=0.5, num_perm=128)
    for r in jl("data/raw/transcripts.jsonl"):
        lsh.insert(r["id"], minhash(shingles(r["transcript"])))
    kept, why = [], {"no_label": 0, "label_fails": 0, "format": 0, "near_dup": 0}
    for i in sorted(tr):
        t, l = tr[i], lab.get(i)
        if not l or not l["label"]:
            why["no_label"] += 1
            continue
        if l["check_fails"]:
            why["label_fails"] += 1
            continue
        if transcript_problems(t["transcript"], t["scenario"]):
            why["format"] += 1
            continue
        m = minhash(shingles(t["transcript"]))
        if lsh.query(m):
            why["near_dup"] += 1
            continue
        lsh.insert(i, m)
        kept.append({"id": i, "transcript": t["transcript"], "label": l["label"], "scenario": t["scenario"],
                     "transcript_provenance": t["provenance"], "label_provenance": l["provenance"]})
    (ROOT / "data/train_extra.jsonl").write_text("".join(json.dumps(r) + "\n" for r in kept))
    print(f"kept {len(kept)} of {len(tr)}; dropped {why}")


if __name__ == "__main__":
    main()
