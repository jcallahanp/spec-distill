# /// script
# requires-python = ">=3.10"
# dependencies = ["vllm>=0.9"]
# ///
"""Serve the student as an OpenAI-compatible API inside an HF Job (port 8000, exposed through the jobs proxy).

  hf jobs uv run --flavor l40sx1 --timeout 60m --expose 8000 --secrets HF_TOKEN eval/serve_job.py

Server-side defaults match how the model was trained and scored: thinking off, temperature 0.
The job ends at --timeout, so it can't run up a bill if nobody stops it.
"""
import os
import sys

MODEL = os.environ.get("MODEL", "jcallahanp/spec-distill-qwen3-8b-merged-v2")
args = ["vllm", "serve", MODEL, "--host", "0.0.0.0", "--port", "8000",
        "--served-model-name", "spec-distill-qwen3-8b", "--max-model-len", "32768", "--max-num-seqs", "8",
        "--override-generation-config", '{"temperature": 0}',
        "--default-chat-template-kwargs", '{"enable_thinking": false}']
print(" ".join(args), flush=True)
os.execvp(args[0], args + sys.argv[1:])
