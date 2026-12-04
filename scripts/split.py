"""Chunk 5: split DeepSeek-labeled calls into train/dev/test and lock test.

  python scripts/split.py           build data/train.jsonl, data/dev.jsonl, data/test.jsonl, data/test.lock
  python scripts/split.py verify    re-hash test files against data/test.lock (exit 1 on mismatch)

Rules:
- Only calls whose DeepSeek label passes every check are eligible (selection uses deterministic checks only).
- Test = 50 calls drawn by seed from the Fable agreement sample IDs (IDs only; Fable output is not read here),
  so every test call also has a Fable reference label (results/fable_sample/labels/, used for scoring only).
- Train = 300, dev = 50 from the remaining eligible calls (seeded shuffle). Extra eligible calls are kept unused.
Records: {id, transcript, label, scenario, transcript_provenance, label_provenance}.
"""
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data"
LOCKED = ["test.jsonl"]


def load(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify():
    lock = json.loads((D / "test.lock").read_text())
    bad = [f for f, h in lock["sha256"].items() if sha(D / f) != h]
    adv = D / "test_adversarial"
    if adv.exists() and "adversarial_sha256" in lock:
        for f, h in lock["adversarial_sha256"].items():
            if sha(adv / f) != h:
                bad.append(f"test_adversarial/{f}")
    print("LOCK OK" if not bad else f"LOCK BROKEN: {bad}")
    return 0 if not bad else 1


def build():
    if (D / "test.lock").exists():
        sys.exit("test.lock exists: test set is locked. Refusing to rebuild.")
    tr = {r["id"]: r for r in load(D / "raw" / "transcripts.jsonl")}
    labels = {r["id"]: r for r in load(D / "raw" / "labels.jsonl")}
    ok = sorted(i for i, r in labels.items() if r["label"] and not r["check_fails"])
    fable_ids = set((ROOT / "results" / "fable_sample" / "ids.txt").read_text().split())
    rng = random.Random(55)
    test = sorted(rng.sample(sorted(fable_ids & set(ok)), 50))
    rest = [i for i in ok if i not in test]
    rng.shuffle(rest)
    train, dev, spare = sorted(rest[:300]), sorted(rest[300:350]), sorted(rest[350:])
    if len(dev) < 50:
        sys.exit(f"not enough eligible calls: {len(ok)}")

    def rec(i):
        return {"id": i, "transcript": tr[i]["transcript"], "label": labels[i]["label"], "scenario": tr[i]["scenario"],
                "transcript_provenance": tr[i]["provenance"], "label_provenance": labels[i]["provenance"]}

    for name, ids in (("train", train), ("dev", dev), ("test", test), ("spare", spare)):
        (D / f"{name}.jsonl").write_text("".join(json.dumps(rec(i)) + "\n" for i in ids))
    lock = {"locked_at": __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
            "sha256": {f: sha(D / f) for f in LOCKED}, "test_ids": test}
    (D / "test.lock").write_text(json.dumps(lock, indent=1) + "\n")
    print(f"eligible {len(ok)}/{len(labels)}; train {len(train)}, dev {len(dev)}, test {len(test)}, spare {len(spare)}")


if __name__ == "__main__":
    sys.exit(verify() if sys.argv[1:] == ["verify"] else build())
