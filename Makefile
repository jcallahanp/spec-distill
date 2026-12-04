# Reproduce every number from stored raw model outputs (no paid calls).
#   make eval                 -> results/$(V)/table.md + scores.json for all models
#   make eval MODEL=<prefix>  -> print scores for one model (e.g. MODEL=qwen3-8b-ft.v2)
#   make checks               -> data checks, provenance, test lock
#   make page                 -> docs/page/index.html from results/$(V)
V ?= v3
PY = .venv/bin/python
STUDENT ?= qwen3-8b-ft.v2
.PHONY: eval checks page
eval:
ifdef MODEL
	@$(PY) -m eval.report results/$(V) > /dev/null
	$(PY) -c "import json;d=json.load(open('results/$(V)/scores.json'));[print(k, json.dumps(v, indent=1)) for k,v in d.items() if k.startswith('$(MODEL)')]"
else
	$(PY) -m eval.report results/$(V)
endif
checks:
	$(PY) scripts/data_checks.py
	$(PY) scripts/provenance_check.py
	$(PY) scripts/split.py verify
page:
	$(PY) docs/page/build_page.py results/$(V) $(STUDENT) qwen3-8b-ft.v1
