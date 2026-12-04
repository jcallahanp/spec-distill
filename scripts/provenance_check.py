"""Fail (exit 1) if any train/dev record was authored by a Claude model or lacks provenance.

Checks every JSON/JSONL record under data/train* and data/dev* (transcript and label provenance).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = ("deepseek/",)  # teacher models allowed in train/dev


def records(path: Path):
    if path.suffix == ".jsonl":
        for i, line in enumerate(path.read_text().splitlines()):
            if line.strip():
                yield f"{path}:{i + 1}", json.loads(line)
    elif path.suffix == ".json":
        yield str(path), json.loads(path.read_text())


def main():
    files = [p for g in ("data/train*", "data/dev*") for d in ROOT.glob(g)
             for p in ([d] if d.is_file() else d.rglob("*")) if p.suffix in (".json", ".jsonl")]
    bad, n = [], 0
    for f in files:
        for where, r in records(f):
            n += 1
            provs = [r.get("provenance"), r.get("transcript_provenance"), r.get("label_provenance")]
            provs = [p for p in provs if p is not None]
            if not provs:
                bad.append(f"{where}: no provenance")
            for p in provs:
                m = str(p.get("author_model", "")).lower()
                if "claude" in m or "anthropic" in m or "fable" in m or not m.startswith(ALLOWED):
                    bad.append(f"{where}: author_model {m!r} not allowed")
                if not p.get("prompt_id"):
                    bad.append(f"{where}: missing prompt_id")
    print(f"checked {n} records in {len(files)} files")
    if bad:
        print("\n".join(bad[:50]))
        print(f"FAIL: {len(bad)} problems")
        return 1
    if n == 0:
        print("FAIL: no train/dev records found")
        return 1
    print("PASS: zero Claude-authored records in train/dev")
    return 0


if __name__ == "__main__":
    sys.exit(main())
