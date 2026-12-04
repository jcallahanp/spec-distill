# /// script
# requires-python = ">=3.10"
# dependencies = ["trl>=0.20", "peft", "transformers", "datasets", "accelerate", "torch", "huggingface_hub"]
# ///
"""LoRA SFT of the student on HF Jobs. Reads ONLY train/dev files from --inputs (never test).

  python train_lora.py --base Qwen/Qwen3-8B --inputs /in --repo jcallahanp/spec-distill-qwen3-8b-lora --epochs 2

Inputs: system.txt, train.jsonl, dev.jsonl (rows {id, transcript, label}).
Prompt = Qwen3 chat template (system + user, enable_thinking=False, generation prompt) -> identical to vLLM inference.
Completion = compact label JSON + <|im_end|>. Loss on completion only.
Pushes adapter to --repo (private) and merged bf16 weights to --repo-merged (private); writes train_log.json there.
"""
import argparse
import json
from pathlib import Path

import torch
from datasets import Dataset
from huggingface_hub import HfApi
from peft import LoraConfig
from transformers import AutoTokenizer
from trl import SFTConfig, SFTTrainer

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True)
ap.add_argument("--inputs", required=True)
ap.add_argument("--repo", required=True)
ap.add_argument("--repo-merged", required=True)
ap.add_argument("--epochs", type=float, default=2)
ap.add_argument("--lr", type=float, default=1e-4)
ap.add_argument("--rank", type=int, default=32)
ap.add_argument("--no-push", action="store_true")
ap.add_argument("--limit", type=int)
a = ap.parse_args()

inp = Path(a.inputs)
assert not any(p.name.startswith("test") for p in inp.iterdir()), "test data must never reach training"
tok = AutoTokenizer.from_pretrained(a.base)
system = (inp / "system.txt").read_text()


def rows(name):
    out = []
    for r in list(map(json.loads, (inp / name).read_text().splitlines()))[: a.limit]:
        prompt = tok.apply_chat_template(
            [{"role": "system", "content": system}, {"role": "user", "content": "Transcript (call 1):\n\n" + r["transcript"]}],
            tokenize=False, add_generation_prompt=True, enable_thinking=False)
        out.append({"prompt": prompt, "completion": json.dumps(r["label"], ensure_ascii=False, separators=(",", ":")) + "<|im_end|>"})
    return Dataset.from_list(out)


train, dev = rows("train.jsonl"), rows("dev.jsonl")
lens = [len(tok(x["prompt"] + x["completion"]).input_ids) for x in train]
print("train seq len max", max(lens), "mean", sum(lens) / len(lens), flush=True)

cfg = SFTConfig(
    output_dir="/tmp/out", num_train_epochs=a.epochs, learning_rate=a.lr, lr_scheduler_type="cosine", warmup_steps=3,
    per_device_train_batch_size=1, gradient_accumulation_steps=8, per_device_eval_batch_size=1,
    gradient_checkpointing=True, bf16=torch.cuda.is_available(), max_length=max(lens) + 16, logging_steps=5,
    eval_strategy="steps", eval_steps=10, save_strategy="no", report_to="none",
    completion_only_loss=True, dataset_kwargs={"add_special_tokens": False},
    model_init_kwargs={"torch_dtype": torch.bfloat16, "attn_implementation": "sdpa"},
)
peft = LoraConfig(r=a.rank, lora_alpha=2 * a.rank, lora_dropout=0.05, task_type="CAUSAL_LM",
                  target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
tr = SFTTrainer(model=a.base, args=cfg, train_dataset=train, eval_dataset=dev, processing_class=tok, peft_config=peft)
first_eval = tr.evaluate()
print("eval before", first_eval, flush=True)
tr.train()
last_eval = tr.evaluate()
print("eval after", last_eval, flush=True)

if a.no_push:
    print("dry run ok", last_eval)
    raise SystemExit(0)
api = HfApi()
log = {"base": a.base, "epochs": a.epochs, "lr": a.lr, "rank": a.rank, "n_train": len(train), "n_dev": len(dev),
       "dev_loss_before": first_eval["eval_loss"], "dev_loss_after": last_eval["eval_loss"], "history": tr.state.log_history}
Path("/tmp/adapter").mkdir(exist_ok=True)
tr.model.save_pretrained("/tmp/adapter")
tok.save_pretrained("/tmp/adapter")
Path("/tmp/adapter/train_log.json").write_text(json.dumps(log, indent=1))
api.create_repo(a.repo, private=True, exist_ok=True)
api.upload_folder(folder_path="/tmp/adapter", repo_id=a.repo)
merged = tr.model.merge_and_unload()
merged.save_pretrained("/tmp/merged", safe_serialization=True)
tok.save_pretrained("/tmp/merged")
api.create_repo(a.repo_merged, private=True, exist_ok=True)
api.upload_folder(folder_path="/tmp/merged", repo_id=a.repo_merged)
print("done", json.dumps({k: v for k, v in log.items() if k != "history"}), flush=True)
