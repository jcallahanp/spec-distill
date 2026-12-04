"""python -m eval.checkfile <record.json> <transcript.txt>  -> prints failed checks, exit 1 if any."""
import json, sys
from eval.checks import check
rec = json.load(open(sys.argv[1])); fails = check(rec, open(sys.argv[2]).read())
print("\n".join(fails) if fails else "PASS"); sys.exit(1 if fails else 0)
