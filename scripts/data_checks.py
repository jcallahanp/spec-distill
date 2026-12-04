"""Chunk 3 checks on generated transcripts. Writes results/data-checks.md; exit 1 on failure.

  python scripts/data_checks.py [data/raw/transcripts.jsonl]

- near-duplicates: MinHash Jaccard on word 5-shingles >= 0.5 -> flagged (and the later one is dropped by build step)
- length spread: lines and characters per transcript, by length bucket
- real names: no integration-vendor names; no participant names beyond the scenario's
- provenance on every record
"""
import json
import re
import statistics as st
import sys
from collections import Counter
from pathlib import Path

from datasketch import MinHash, MinHashLSH

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.teacher import transcript_problems  # noqa: E402

VENDORS = ["boomi", "mulesoft", "workato", "zapier", "informatica", "jitterbit", "snaplogic", "celigo", "tray.io",
           "make.com", "dell", "salesforce integration cloud", "azure logic apps", "aws glue", "fivetran", "talend"]


def shingles(text, k=5):
    words = re.findall(r"\w+", re.sub(r"^\[.*?\] [^:]+:", "", text.lower(), flags=re.M))
    return {" ".join(words[i:i + k]) for i in range(max(1, len(words) - k + 1))}


def minhash(s):
    m = MinHash(num_perm=128)
    for x in s:
        m.update(x.encode())
    return m


def main(path="data/raw/transcripts.jsonl"):
    rows = [json.loads(l) for l in (ROOT / path).read_text().splitlines() if l.strip()]
    lsh = MinHashLSH(threshold=0.5, num_perm=128)
    mh, dups, fails = {}, [], []
    for r in rows:
        m = minhash(shingles(r["transcript"]))
        for other in lsh.query(m):
            dups.append((other, r["id"], round(m.jaccard(mh[other]), 2)))
        lsh.insert(r["id"], m)
        mh[r["id"]] = m
        low = r["transcript"].lower()
        hits = [v for v in VENDORS if re.search(r"\b" + re.escape(v) + r"\b", low)]
        if hits:
            fails.append(f"{r['id']}: names integration vendor(s) {hits}")
        for p in transcript_problems(r["transcript"], r["scenario"]):
            fails.append(f"{r['id']}: {p}")
        prov = r.get("provenance") or {}
        if not prov.get("author_model", "").startswith("deepseek/") or not prov.get("prompt_id"):
            fails.append(f"{r['id']}: bad provenance {prov}")
    by_len = {}
    for r in rows:
        by_len.setdefault(r["scenario"]["length"], []).append(len(r["transcript"].splitlines()))
    chars = [len(r["transcript"]) for r in rows]
    out = ["# Data checks (chunk 3)", "", f"Transcripts: {len(rows)}", "",
           "## Length spread", "| bucket | n | lines min/median/max |", "|---|---|---|"]
    for k in ("short", "medium", "long"):
        v = by_len.get(k, [])
        if v:
            out.append(f"| {k} | {len(v)} | {min(v)}/{int(st.median(v))}/{max(v)} |")
    out += ["", f"Characters: min {min(chars)}, median {int(st.median(chars))}, max {max(chars)}", "",
            "## Coverage", f"Industries: {dict(Counter(r['scenario']['industry'] for r in rows))}", "",
            f"System pairs: {len({r['scenario']['systems']['pair_id'] for r in rows})}", "",
            f"## Near-duplicates (MinHash 5-shingle Jaccard >= 0.5): {len(dups)}"]
    out += [f"- {a} ~ {b} ({j})" for a, b, j in dups]
    out += ["", f"## Problems: {len(fails)}"] + [f"- {f}" for f in fails]
    ok = not fails and not dups
    out += ["", f"**Result: {'PASS' if ok else 'FAIL'}**"]
    (ROOT / "results" / "data-checks.md").write_text("\n".join(out) + "\n")
    print("\n".join(out[-12:]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
