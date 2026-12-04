"""Budget ledger with a hard cap.

  python scripts/budget.py check <est_usd>        exit 1 if spent + est would cross the cap
  python scripts/budget.py log <usd> <provider> <step> [note]
  python scripts/budget.py total
Ledger: results/ledger.jsonl (one JSON object per paid call or batch).
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "results" / "ledger.jsonl"
CAP = float(os.environ.get("BUDGET_CAP_USD", "60"))


def spent() -> float:
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(l)["usd"] for l in LEDGER.read_text().splitlines() if l.strip())


def check(est: float) -> bool:
    return spent() + est <= CAP


def log(usd: float, provider: str, step: str, note: str = "", **extra) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "usd": round(float(usd), 6),
           "provider": provider, "step": step, "note": note, **extra}
    with LEDGER.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def require(est: float) -> None:
    """Raise if the estimate would cross the cap. Call before every paid batch."""
    if not check(est):
        raise SystemExit(f"BUDGET STOP: spent ${spent():.2f} + est ${est:.2f} > cap ${CAP:.2f}")


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "total"
    if cmd == "check":
        est = float(argv[2])
        ok = check(est)
        print(f"spent ${spent():.4f} + est ${est:.4f} vs cap ${CAP:.2f}: {'OK' if ok else 'STOP'}")
        return 0 if ok else 1
    if cmd == "log":
        log(float(argv[2]), argv[3], argv[4], " ".join(argv[5:]))
        print(f"logged; total ${spent():.4f}")
        return 0
    print(f"spent ${spent():.4f} of ${CAP:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
