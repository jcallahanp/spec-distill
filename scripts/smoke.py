"""One tiny call per provider; logs cost to results/ledger.jsonl. Usage: python scripts/smoke.py anthropic|openrouter|bedrock"""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scripts import budget
from eval.prices import cost


def secret(name):
    return subprocess.run(["secret", "get", name], capture_output=True, text=True, check=True).stdout.strip()


def anthropic_smoke():
    if __import__("os").environ.get("ALLOW_ANTHROPIC_API_BILLING") != "yes-john-approved":
        raise SystemExit("Anthropic API billing is disabled (John, 2026-12-04). Use Max-plan Claude Code subagents.")
    import anthropic
    c = anthropic.Anthropic(api_key=secret("ANTHROPIC_API_KEY"))
    for m in ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-fable-5-2"]:
        budget.require(0.05)
        r = c.messages.create(model=m, max_tokens=200, output_config={"effort": "low"},
                              messages=[{"role": "user", "content": "Reply with the single word: ok"}])
        usd = cost(m, r.usage.input_tokens, r.usage.output_tokens)
        budget.log(usd, "anthropic", "chunk1-smoke", m, tokens_in=r.usage.input_tokens, tokens_out=r.usage.output_tokens)
        txt = "".join(b.text for b in r.content if b.type == "text")
        print(m, r.stop_reason, repr(txt[:20]), r.usage.input_tokens, r.usage.output_tokens, f"${usd:.5f}")


if __name__ == "__main__":
    {"anthropic": anthropic_smoke}[sys.argv[1]]()
