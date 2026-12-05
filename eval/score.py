"""The ONE scorer for every model. Deterministic; no LLM.

  python -m eval.score <gold.jsonl> <pred.jsonl> <transcripts.jsonl> [--out results/x.json]

gold/pred rows: {"id", "label"|"output"(raw text), "latency_s"?, "usd"?}; transcripts rows: {"id", "transcript"}.

Per call:
  schema_valid      output parses as JSON and passes the JSON Schema
  checks_pass       passes every call-to-spec deterministic check (eval/checks.py)
  req P/R/F1        predicted vs gold requirements, matched one-to-one (see match())
  con P/R/F1        same for constraints
  hallucinated      requirements+constraints whose quote is NOT in the transcript (or bad timestamp)
Aggregates: schema-valid %, micro req/con F1, mean hallucinated per call, p50/p95 latency, $ per 1,000 calls.
Invalid/unparseable outputs count as zero predictions (they hurt recall) and as not schema-valid.
"""
import json
import re
import statistics as st
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.checks import SCHEMA, check, norm  # noqa: E402

VALIDATOR = Draft202012Validator(SCHEMA)

# Extra metric: call-to-spec's own checks (stricter: quote on the cited line, by the cited speaker), imported
# read-only from ~/projects/call-to-spec-oss so they cannot drift. The main checks_pass column is unchanged.
CTS = Path.home() / "projects/call-to-spec-oss/python"
try:
    sys.path.insert(0, str(CTS))
    from pipeline.checks import check as cts_check  # noqa: E402
    import subprocess as _sp
    CTS_COMMIT = _sp.run(["git", "-C", str(CTS), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
except Exception:  # repo absent: column reported as None
    cts_check, CTS_COMMIT = None, None


def parse(row):
    if "label" in row and row["label"] is not None:
        return row["label"] if isinstance(row["label"], dict) else None
    t = (row.get("output") or "").strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0] if "\n" in t else t
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j < 0:
        return None
    try:
        return json.loads(t[i:j + 1])
    except json.JSONDecodeError:
        return None


def items(rec, key):
    try:
        return [x for x in rec.get(key, []) if isinstance(x, dict)]
    except AttributeError:
        return []


def sim(a, b):
    """Similarity of two requirement/constraint items in [0,1]."""
    sa, sb = a.get("source") or {}, b.get("source") or {}
    qa, qb = norm(str(sa.get("quote", ""))), norm(str(sb.get("quote", "")))
    quote = 0.0
    if qa and qb:
        if qa in qb or qb in qa:
            quote = 1.0
        else:
            ta, tb = set(qa.split()), set(qb.split())
            quote = len(ta & tb) / max(1, len(ta | tb))
    same_ts = 1.0 if sa.get("timestamp") and sa.get("timestamp") == sb.get("timestamp") else 0.0
    stmt = fuzz.token_set_ratio(norm(str(a.get("statement", ""))), norm(str(b.get("statement", "")))) / 100
    return max(quote, 0.5 * same_ts + 0.5 * stmt, stmt if stmt >= 0.85 else 0.0)


def match(pred, gold, thr=0.6):
    """Greedy one-to-one matching on similarity >= thr. Returns number of matched pairs."""
    pairs = sorted(((sim(p, g), i, j) for i, p in enumerate(pred) for j, g in enumerate(gold)), reverse=True)
    used_p, used_g, n = set(), set(), 0
    for s, i, j in pairs:
        if s < thr:
            break
        if i in used_p or j in used_g:
            continue
        used_p.add(i)
        used_g.add(j)
        n += 1
    return n


def hallucinated(rec, transcript):
    tn, stamps = norm(transcript), set(re.findall(r"\b\d{1,2}:\d{2}(?::\d{2})?\b", transcript))
    n = 0
    for x in items(rec, "requirements") + items(rec, "constraints"):
        s = x.get("source") or {}
        q = norm(str(s.get("quote", "")))
        if len(q) < 8 or q not in tn or s.get("timestamp") not in stamps:
            n += 1
    return n


def prf(tp, np_, ng):
    p = tp / np_ if np_ else (1.0 if ng == 0 else 0.0)
    r = tp / ng if ng else (1.0 if np_ == 0 else 0.0)
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def check_items(rec):
    """Number of individual checks call-to-spec runs on a record: one per cited source, per id, per must-have
    (acceptance criteria), per topic_coverage entry, plus one per merged call."""
    if not isinstance(rec, dict):
        return 0
    srcs = len(items(rec, "requirements")) + len(items(rec, "constraints")) + sum(
        len(c.get("sources", [])) for c in items(rec, "conflicts"))
    ids = sum(len(items(rec, k)) for k in ("requirements", "constraints", "assumptions", "open_questions"))
    musts = sum(1 for r in items(rec, "requirements") if r.get("priority") == "must")
    return srcs + ids + musts + len(rec.get("topic_coverage") or {}) + len((rec.get("call") or {}).get("calls_merged") or [])


def score_call(gold, pred, transcript):
    valid = pred is not None and not any(True for _ in VALIDATOR.iter_errors(pred))
    out = {"schema_valid": valid, "parsed": pred is not None}
    out["checks_pass"] = bool(valid and not check(pred, transcript))
    out["cts_checks_pass"] = bool(valid and not cts_check(pred, {1: transcript})) if cts_check else None
    # Per-check view: an invalid record fails as many checks as the reference record has.
    if valid and cts_check:
        n_items = check_items(pred)
        out["check_items"], out["check_fails"] = n_items, min(n_items, len(cts_check(pred, {1: transcript})))
    else:
        n_items = check_items(gold)
        out["check_items"], out["check_fails"] = n_items, n_items
    pr = pred if isinstance(pred, dict) else {}
    for key, short in (("requirements", "req"), ("constraints", "con")):
        P, G = items(pr, key), items(gold, key)
        tp = match(P, G)
        out[f"{short}_tp"], out[f"{short}_np"], out[f"{short}_ng"] = tp, len(P), len(G)
    out["hallucinated"] = hallucinated(pr, transcript) if pr else 0
    return out


def aggregate(per_call, latencies, costs):
    n = len(per_call)
    agg = {"n": n, "schema_valid_pct": 100 * sum(c["schema_valid"] for c in per_call) / n,
           "checks_pass_pct": 100 * sum(c["checks_pass"] for c in per_call) / n,
           "cts_checks_pass_pct": (100 * sum(bool(c.get("cts_checks_pass")) for c in per_call) / n
                                   if cts_check else None), "cts_commit": CTS_COMMIT}
    for s in ("req", "con"):
        p, r, f = prf(sum(c[f"{s}_tp"] for c in per_call), sum(c[f"{s}_np"] for c in per_call),
                      sum(c[f"{s}_ng"] for c in per_call))
        agg.update({f"{s}_precision": p, f"{s}_recall": r, f"{s}_f1": f})
    ti = sum(c.get("check_items", 0) for c in per_call)
    agg["check_item_pass_pct"] = 100 * (ti - sum(c.get("check_fails", 0) for c in per_call)) / ti if ti else None
    agg["hallucinated_per_call"] = sum(c["hallucinated"] for c in per_call) / n
    lat = sorted(x for x in latencies if x is not None)
    if lat:
        agg["latency_p50_s"] = st.median(lat)
        agg["latency_p95_s"] = lat[min(len(lat) - 1, int(round(0.95 * (len(lat) - 1))))]
    c = [x for x in costs if x is not None]
    if c:
        agg["usd_per_1000_calls"] = 1000 * sum(c) / len(c)
    return agg


def load(p):
    return {r["id"]: r for r in (json.loads(l) for l in Path(p).read_text().splitlines() if l.strip())}


def score_files(gold_p, pred_p, tr_p):
    gold, pred, tr = load(gold_p), load(pred_p), load(tr_p)
    per = {}
    for i, g in gold.items():
        p = pred.get(i, {})
        per[i] = score_call(g["label"], parse(p) if p else None, tr[i]["transcript"])
    lat = [pred.get(i, {}).get("latency_s") for i in gold]
    usd = [pred.get(i, {}).get("usd") for i in gold]
    return aggregate(list(per.values()), lat, usd), per


def main(argv):
    gold_p, pred_p, tr_p = argv[1:4]
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    agg, per = score_files(gold_p, pred_p, tr_p)
    print(json.dumps(agg, indent=1))
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps({"aggregate": agg, "per_call": per}, indent=1))


if __name__ == "__main__":
    main(sys.argv)
