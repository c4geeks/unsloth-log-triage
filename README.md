# Unsloth log triage fine-tune

Companion repo for [Fine-Tune an LLM with Unsloth: Gemma 4 QLoRA and a Measured Eval](https://computingforgeeks.com/fine-tune-llm-unsloth-qlora/) on computingforgeeks.com.

| File | What it does |
|---|---|
| `gen_data.py` | Writes `train.jsonl` (800 rows) and `test.jsonl` (200 held-out rows: 120 seen templates, 80 unseen) |
| `score.py` | Parses the first JSON object in each answer and reports per-field accuracy, JSON-only rate and exact match |
| `eval_ollama.py` | Scores an Ollama model on `test.jsonl` through `/api/chat` at temperature 0 |
| `train.py` | QLoRA fine-tune of `unsloth/gemma-4-E4B-it` with Unsloth and TRL |
| `eval_hf.py` | Scores the saved LoRA adapter on the same rows |
| `export_gguf.py` | Exports the adapter to a q4_k_m GGUF in `cfg_logtriage_gguf/` |

```
python3 gen_data.py
python3 eval_ollama.py gemma4:e4b
python3 train.py
python3 eval_hf.py unsloth/gemma-4-E4B-it results_base.json
python3 eval_hf.py cfg_logtriage_lora results_tuned.json
python3 export_gguf.py
```

Versions used in the article: unsloth 2026.12.14, unsloth-zoo 2026.12.11, trl 1.20.0, Ollama 0.40.25.

MIT licensed.
