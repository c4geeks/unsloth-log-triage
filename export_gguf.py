from unsloth import FastModel

model, tokenizer = FastModel.from_pretrained(
    model_name = "cfg_logtriage_lora",
    max_seq_length = 1024,
    load_in_4bit = True,
)
model.save_pretrained_gguf("cfg_logtriage", tokenizer, quantization_method = "q4_k_m")
