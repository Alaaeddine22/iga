"""
LoRA Fine-Tuning Script
========================
Fine-tunes a base model using LoRA (Low-Rank Adaptation).
Designed for GTX 1050 Ti (4GB VRAM):
  - Rank 8, Alpha 32
  - Gradient checkpointing
  - FP16 on CUDA
  - Target modules: query, value projections

Usage:
  python training/lora_finetune.py
  python training/lora_finetune.py --model distilgpt2 --epochs 5
"""

import os
import sys
import argparse
import torch
from pathlib import Path
from loguru import logger

# ── Args ──────────────────────────────────────────────────────────
parser = argparse.ArgumentParser(description="LoRA Fine-Tuning for AGI Agent")
parser.add_argument("--model",     default="distilgpt2",  help="Base model (distilgpt2, gpt2, gpt2-medium)")
parser.add_argument("--data",      default="training/data/data.txt", help="Training data file")
parser.add_argument("--output",    default="training/lora_model",    help="Output directory")
parser.add_argument("--epochs",    type=int,   default=3,    help="Training epochs")
parser.add_argument("--rank",      type=int,   default=8,    help="LoRA rank")
parser.add_argument("--lr",        type=float, default=3e-4, help="Learning rate")
parser.add_argument("--batch",     type=int,   default=1,    help="Batch size (keep 1 for 4GB VRAM)")
parser.add_argument("--grad_acc",  type=int,   default=8,    help="Gradient accumulation steps")
parser.add_argument("--max_len",   type=int,   default=256,  help="Max sequence length")
args = parser.parse_args()


def check_dependencies():
    try:
        import peft
        import transformers
        import datasets
        logger.success("All LoRA dependencies available")
    except ImportError as e:
        logger.error(f"Missing: {e}")
        logger.info("Install with: pip install peft transformers datasets accelerate")
        sys.exit(1)


def load_data(data_path: str) -> list:
    """Load and chunk training data."""
    if not Path(data_path).exists():
        logger.error(f"Data file not found: {data_path}")
        sys.exit(1)

    with open(data_path, "r", encoding="utf-8") as f:
        text = f.read()

    # Split into chunks
    words = text.split()
    chunk_size = args.max_len // 2
    chunks = [" ".join(words[i:i+chunk_size]) for i in range(0, len(words), chunk_size)]
    logger.info(f"Loaded {len(chunks)} text chunks from {data_path}")
    return chunks


def main():
    check_dependencies()

    from peft import LoraConfig, get_peft_model, TaskType
    from transformers import (
        AutoModelForCausalLM, AutoTokenizer,
        TrainingArguments, Trainer, DataCollatorForLanguageModeling
    )
    from datasets import Dataset

    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"Device: {device.upper()}")

    if device == "cuda":
        gpu = torch.cuda.get_device_properties(0)
        logger.info(f"GPU: {gpu.name} | VRAM: {gpu.total_memory/(1024**3):.1f}GB")

    # ── Load tokenizer + model ────────────────────────────────────
    logger.info(f"Loading base model: {args.model}")
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        torch_dtype=torch.float16 if device == "cuda" else torch.float32,
    )

    # ── Apply LoRA ────────────────────────────────────────────────
    logger.info(f"Applying LoRA (rank={args.rank})")
    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=args.rank,
        lora_alpha=args.rank * 4,
        target_modules=["c_attn"] if "gpt2" in args.model else ["q_proj", "v_proj"],
        lora_dropout=0.05,
        bias="none",
    )
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    # ── Prepare dataset ───────────────────────────────────────────
    chunks = load_data(args.data)

    def tokenize(examples):
        return tokenizer(
            examples["text"],
            truncation=True,
            max_length=args.max_len,
            padding="max_length",
        )

    dataset = Dataset.from_dict({"text": chunks}).map(tokenize, batched=True)
    dataset = dataset.remove_columns(["text"])
    dataset.set_format("torch")

    train_size = int(0.9 * len(dataset))
    train_ds   = dataset.select(range(train_size))
    eval_ds    = dataset.select(range(train_size, len(dataset)))

    # ── Training args ─────────────────────────────────────────────
    os.makedirs(args.output, exist_ok=True)
    training_args = TrainingArguments(
        output_dir=args.output,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=args.grad_acc,
        learning_rate=args.lr,
        weight_decay=0.01,
        warmup_steps=50,
        fp16=(device == "cuda"),
        logging_steps=10,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        report_to="none",
        dataloader_num_workers=0,
        gradient_checkpointing=(device == "cuda"),
    )

    data_collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False)

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=eval_ds,
        data_collator=data_collator,
    )

    # ── Train ─────────────────────────────────────────────────────
    logger.info("Starting LoRA fine-tuning...")
    trainer.train()

    # ── Save ─────────────────────────────────────────────────────
    model.save_pretrained(args.output)
    tokenizer.save_pretrained(args.output)
    logger.success(f"LoRA model saved to: {args.output}")
    logger.info(f"To use this model, set MODEL_PATH={args.output} in your .env")


if __name__ == "__main__":
    main()
