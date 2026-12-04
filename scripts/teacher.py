"""DeepSeek teacher via OpenRouter: write transcripts, write labels.

  python scripts/teacher.py transcripts [scenarios=data/scenarios.jsonl] [out=data/raw/transcripts.jsonl] [limit]
  python scripts/teacher.py labels [transcripts=data/raw/transcripts.jsonl] [out=data/raw/labels.jsonl] [limit]

Every output record carries provenance {author_model, prompt_id}. Responses are cached in data/raw_cache/ (git-ignored)
so reruns cost nothing. Cost per call comes from OpenRouter's usage accounting and goes to results/ledger.jsonl.
"""
import concurrent.futures as cf
import hashlib
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import budget  # noqa: E402
from eval.checks import check  # noqa: E402

MODEL = "deepseek/deepseek-v4.1-flash-1017"
CACHE = ROOT / "data" / "raw_cache"
SCHEMA_TXT = (ROOT / "reference" / "schema" / "requirements.schema.json").read_text()
EXTRACT_TXT = (ROOT / "reference" / "prompts" / "extract.md").read_text()
TRANSCRIPT_TXT = (ROOT / "prompts" / "transcript.md").read_text()
PROMPT_IDS = {"transcript": "transcript.md@" + hashlib.sha256(TRANSCRIPT_TXT.encode()).hexdigest()[:8],
              "label": "extract.md@" + hashlib.sha256(EXTRACT_TXT.encode()).hexdigest()[:8]}
_lock = threading.Lock()
_client = None


def client():
    global _client
    if _client is None:
        from openai import OpenAI
        key = subprocess.run(["secret", "get", "OPENROUTER_API_KEY"], capture_output=True, text=True, check=True).stdout.strip()
        _client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key, timeout=600)
    return _client


def label_system():
    return (EXTRACT_TXT + "\n\nReturn ONLY one JSON object that validates against this JSON Schema "
            "(no markdown fences, no commentary):\n" + SCHEMA_TXT)


def chat(messages, step, max_tokens=16000, json_mode=False, temperature=0.8):
    """One cached call. Returns (text, usd)."""
    body = {"model": MODEL, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    cp = CACHE / f"{h}.json"
    if cp.exists():
        return json.loads(cp.read_text())["text"], 0.0
    budget.require(0.05)
    for attempt in range(5):
        try:
            r = client().chat.completions.create(**body, extra_body={"usage": {"include": True}})
            break
        except Exception as e:  # network / 429 / 5xx
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))
            print(f"retry {attempt + 1}: {type(e).__name__}: {str(e)[:120]}", file=sys.stderr)
    text = r.choices[0].message.content or ""
    u = r.usage
    usd = float(getattr(u, "cost", None) or (u.model_extra or {}).get("cost") or 0.0)
    with _lock:
        budget.log(usd, "openrouter", step, MODEL, tokens_in=u.prompt_tokens, tokens_out=u.completion_tokens)
        CACHE.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps({"text": text, "usd": usd, "finish": r.choices[0].finish_reason}))
    return text, usd


def write_transcript(sc):
    spec = {k: v for k, v in sc.items() if k not in ("trait_desc", "messiness_desc")}
    spec["difficulty_traits"] = sc["trait_desc"]
    spec["messiness"] = f"{sc['messiness']}: {sc['messiness_desc']}"
    spec["start_timestamp"] = f"00:00:{sc['start_offset_s']:02d}"
    prompt = TRANSCRIPT_TXT.replace("{scenario}", json.dumps(spec, indent=1))
    text, _ = chat([{"role": "user", "content": prompt}], "chunk3-transcripts", max_tokens=8000, temperature=1.0)
    return {"id": sc["scenario_id"], "scenario": sc, "transcript": text.strip() + "\n",
            "provenance": {"author_model": MODEL, "prompt_id": PROMPT_IDS["transcript"]}}


def strip_fences(t):
    t = t.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    return t


def write_label(rec, tries=3):
    msgs = [{"role": "system", "content": label_system()},
            {"role": "user", "content": "Transcript (call 1):\n\n" + rec["transcript"]}]
    fails, label = ["no attempt"], None
    for i in range(tries):
        text, _ = chat(msgs, "chunk4-labels", max_tokens=16000, json_mode=True, temperature=0.2 if i == 0 else 0.6)
        try:
            label = json.loads(strip_fences(text))
            fails = check(label, rec["transcript"])
        except json.JSONDecodeError as e:
            label, fails = None, [f"invalid JSON: {e}"]
        if not fails:
            break
        # Feedback comes only from the deterministic checker (no Claude involvement).
        msgs = msgs + [{"role": "assistant", "content": text},
                       {"role": "user", "content": "Your record failed these checks. Return the corrected full JSON object.\n- "
                        + "\n- ".join(fails[:30])}]
    return {"id": rec["id"], "label": label, "check_fails": fails, "attempts": i + 1,
            "provenance": {"author_model": MODEL, "prompt_id": PROMPT_IDS["label"]}}


def run(fn, rows, out, workers=8):
    out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {json.loads(l)["id"] for l in out.read_text().splitlines() if l.strip()}
    todo = [r for r in rows if (r.get("scenario_id") or r.get("id")) not in done]
    print(f"{len(done)} done, {len(todo)} to do")
    with cf.ThreadPoolExecutor(workers) as ex, out.open("a") as f:
        futs = {ex.submit(fn, r): r for r in todo}
        for n, fu in enumerate(cf.as_completed(futs), 1):
            try:
                res = fu.result()
            except SystemExit as e:  # budget stop
                print(e)
                ex.shutdown(cancel_futures=True)
                raise
            except Exception as e:
                print(f"FAILED {futs[fu].get('scenario_id') or futs[fu].get('id')}: {e}", file=sys.stderr)
                continue
            with _lock:
                f.write(json.dumps(res) + "\n")
                f.flush()
            if n % 20 == 0:
                print(f"{n}/{len(todo)}  spent ${budget.spent():.3f}")
    print(f"done. total spent ${budget.spent():.3f}")


def load(p):
    return [json.loads(l) for l in (ROOT / p).read_text().splitlines() if l.strip()]


if __name__ == "__main__":
    cmd = sys.argv[1]
    a = sys.argv[2:]
    if cmd == "transcripts":
        rows = load(a[0] if a else "data/scenarios.jsonl")
        rows = rows[: int(a[2])] if len(a) > 2 else rows
        run(write_transcript, rows, a[1] if len(a) > 1 else "data/raw/transcripts.jsonl")
    elif cmd == "labels":
        rows = load(a[0] if a else "data/raw/transcripts.jsonl")
        rows = rows[: int(a[2])] if len(a) > 2 else rows
        run(write_label, rows, a[1] if len(a) > 1 else "data/raw/labels.jsonl")
