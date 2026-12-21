import sys, json, time
from unsloth import FastModel
from unsloth.chat_templates import get_chat_template
import torch
from score import score, report

model_name, out_file = sys.argv[1], sys.argv[2]
model, tokenizer = FastModel.from_pretrained(
    model_name = model_name,
    max_seq_length = 1024,
    load_in_4bit = True,
)
tokenizer = get_chat_template(tokenizer, chat_template = "gemma-4")
FastModel.for_inference(model)
tok = getattr(tokenizer, "tokenizer", tokenizer)
tok.padding_side = "left"

rows = [json.loads(l) for l in open("test.jsonl")]
prompts = [tok.apply_chat_template(r["conversations"][:2], tokenize = False,
                                   add_generation_prompt = True) for r in rows]
print("first prompt:", repr(prompts[0][-160:]))

outputs, start = [], time.time()
for i in range(0, len(prompts), 20):
    batch = tok(prompts[i:i + 20], return_tensors = "pt", padding = True,
                add_special_tokens = False).to("cuda")
    with torch.no_grad():
        gen = model.generate(**batch, max_new_tokens = 64, do_sample = False, use_cache = True)
    for seq in gen[:, batch["input_ids"].shape[1]:]:
        outputs.append(tok.decode(seq, skip_special_tokens = True))
print(f"generated {len(outputs)} answers in {time.time() - start:.1f}s")

stats, preds = score(rows, outputs)
report(f"model: {model_name}", stats)
json.dump({"stats": stats, "preds": preds}, open(out_file, "w"), indent = 1)
