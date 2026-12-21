from unsloth import FastModel
from unsloth.chat_templates import get_chat_template, train_on_responses_only
from datasets import load_dataset
from trl import SFTTrainer, SFTConfig
import torch

model, tokenizer = FastModel.from_pretrained(
    model_name = "unsloth/gemma-4-E4B-it",
    max_seq_length = 1024,
    load_in_4bit = True,
)

model = FastModel.get_peft_model(
    model,
    finetune_vision_layers = False,
    finetune_language_layers = True,
    finetune_attention_modules = True,
    finetune_mlp_modules = True,
    r = 16,
    lora_alpha = 16,
    lora_dropout = 0,
    bias = "none",
    random_state = 3407,
)

tokenizer = get_chat_template(tokenizer, chat_template = "gemma-4")
dataset = load_dataset("json", data_files = "train.jsonl", split = "train")

def to_text(examples):
    return {"text": [tokenizer.apply_chat_template(c, tokenize = False).removeprefix("<bos>")
                     for c in examples["conversations"]]}

dataset = dataset.map(to_text, batched = True)

trainer = SFTTrainer(
    model = model,
    tokenizer = tokenizer,
    train_dataset = dataset,
    args = SFTConfig(
        dataset_text_field = "text",
        max_length = 1024,
        per_device_train_batch_size = 4,
        gradient_accumulation_steps = 4,
        warmup_steps = 5,
        num_train_epochs = 2,
        learning_rate = 2e-4,
        logging_steps = 5,
        optim = "adamw_8bit",
        weight_decay = 0.001,
        lr_scheduler_type = "linear",
        seed = 3407,
        output_dir = "outputs",
        report_to = "none",
    ),
)
trainer = train_on_responses_only(
    trainer,
    instruction_part = "<|turn>user\n",
    response_part = "<|turn>model\n",
)

stats = trainer.train()
print(f"train_runtime_s: {stats.metrics['train_runtime']:.1f}")
print(f"peak reserved VRAM GB: {torch.cuda.max_memory_reserved() / 1e9:.2f}")
model.save_pretrained("cfg_logtriage_lora")
tokenizer.save_pretrained("cfg_logtriage_lora")
