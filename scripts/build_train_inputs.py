"""Build build/jobin_train/ for the LoRA job from data/train.jsonl + data/dev.jsonl ONLY (never data/test*)."""
import json, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.prompt import SYSTEM
out = ROOT / "build" / (sys.argv[1] if len(sys.argv) > 1 else "jobin_train")
shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
(out / "system.txt").write_text(SYSTEM)
extra = sys.argv[2:]  # optional extra train files (chunk 9)
for name, srcs in (("train", ["data/train.jsonl"] + extra), ("dev", ["data/dev.jsonl"])):
    rows = [json.loads(l) for s in srcs for l in (ROOT / s).read_text().splitlines() if l.strip()]
    assert all("test" not in s for s in srcs)
    (out / f"{name}.jsonl").write_text("".join(json.dumps({"id": r["id"], "transcript": r["transcript"], "label": r["label"]}) + "\n" for r in rows))
    print(name, len(rows))
shutil.copy(ROOT / "train" / "train_lora.py", out / "train_lora.py")
