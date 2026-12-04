"""Build build/jobin_train/ for the LoRA job from data/train.jsonl + data/dev.jsonl ONLY (never data/test*)."""
import json, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.prompt import SYSTEM
SCHEMA = json.loads((ROOT / "reference/schema/requirements.schema.json").read_text())


def _resolve(sch):
    return SCHEMA["$defs"][sch["$ref"].split("/")[-1]] if "$ref" in sch else sch


def canon(x, sch=SCHEMA):
    """Reorder object keys to the schema's property order (formatting only; values untouched)."""
    sch = _resolve(sch)
    if isinstance(x, dict) and "properties" in sch:
        props = sch["properties"]
        keys = [k for k in props if k in x] + [k for k in x if k not in props]
        return {k: canon(x[k], props.get(k, {})) for k in keys}
    if isinstance(x, list) and "items" in sch:
        return [canon(v, sch["items"]) for v in x]
    return x
out = ROOT / "build" / (sys.argv[1] if len(sys.argv) > 1 else "jobin_train")
shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
(out / "system.txt").write_text(SYSTEM)
extra = sys.argv[2:]  # optional extra train files (chunk 9)
for name, srcs in (("train", ["data/train.jsonl"] + extra), ("dev", ["data/dev.jsonl"])):
    rows = [json.loads(l) for s in srcs for l in (ROOT / s).read_text().splitlines() if l.strip()]
    assert all("test" not in s for s in srcs)
    (out / f"{name}.jsonl").write_text("".join(json.dumps({"id": r["id"], "transcript": r["transcript"], "label": canon(r["label"])}) + "\n" for r in rows))
    print(name, len(rows))
shutil.copy(ROOT / "train" / "train_lora.py", out / "train_lora.py")
