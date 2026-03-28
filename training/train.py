"""
Mini-GPT Training Script
========================
Trains a custom GPT-2 style model from scratch on your corpus.
Optimized for GTX 1050 Ti (4GB VRAM) with CUDA 11.8.

Usage:
    python training/train.py

Output:
    training/model/  ← your trained model (use in agent/brain.py)
"""

import os
import sys
import math
import torch
from pathlib import Path
from datasets import Dataset
from transformers import (
    GPT2Config,
    GPT2LMHeadModel,
    AutoTokenizer,
    DataCollatorForLanguageModeling,
    Trainer,
    TrainingArguments,
    EarlyStoppingCallback,
)
from rich.console import Console
from rich.progress import track
from rich.panel import Panel
from rich.table import Table

# Add root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from training.config import MODEL_CONFIG, TRAINING_CONFIG

console = Console()


def print_header():
    console.print(Panel.fit(
        "[bold cyan]🧠 Mini-GPT Training System[/bold cyan]\n"
        "[dim]AGI Agent — Custom Language Model Trainer[/dim]",
        border_style="cyan"
    ))


def check_gpu():
    """Check and display GPU information."""
    table = Table(title="Hardware Check")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")

    if torch.cuda.is_available():
        gpu = torch.cuda.get_device_name(0)
        vram = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
        table.add_row("GPU", f"✅ {gpu}")
        table.add_row("VRAM", f"{vram:.1f} GB")
        table.add_row("CUDA", torch.version.cuda)
        device = "cuda"
    else:
        table.add_row("GPU", "❌ Not found — using CPU (slow!)")
        device = "cpu"

    table.add_row("PyTorch", torch.__version__)
    console.print(table)
    return device


def load_data(data_path: str) -> list:
    """Load and split training text into chunks."""
    console.print(f"\n[cyan]📂 Loading data from:[/cyan] {data_path}")

    if not os.path.exists(data_path):
        console.print(f"[red]❌ Data file not found: {data_path}[/red]")
        sys.exit(1)

    with open(data_path, "r", encoding="utf-8") as f:
        text = f.read()

    # Split into sentences
    sentences = [s.strip() for s in text.split("\n") if s.strip()]
    console.print(f"[green]✅ Loaded {len(sentences)} training examples[/green]")
    return sentences


def tokenize_data(sentences: list, tokenizer, max_length: int) -> Dataset:
    """Tokenize all training examples."""
    console.print("\n[cyan]🔤 Tokenizing data...[/cyan]")

    def tokenize_fn(examples):
        tokenized = tokenizer(
            examples["text"],
            truncation=True,
            max_length=max_length,
            padding="max_length",
            return_special_tokens_mask=True,
        )
        return tokenized

    dataset = Dataset.from_dict({"text": sentences})
    tokenized = dataset.map(
        tokenize_fn,
        batched=True,
        remove_columns=["text"],
        desc="Tokenizing"
    )
    console.print(f"[green]✅ Tokenized {len(tokenized)} examples[/green]")
    return tokenized


def build_model(config_dict: dict) -> GPT2LMHeadModel:
    """Build mini-GPT model from scratch."""
    console.print("\n[cyan]🏗️  Building Mini-GPT architecture...[/cyan]")

    config = GPT2Config(**config_dict)
    model = GPT2LMHeadModel(config)

    # Count parameters
    total_params = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)

    table = Table(title="Model Architecture")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="yellow")
    table.add_row("Layers", str(config_dict["n_layer"]))
    table.add_row("Attention Heads", str(config_dict["n_head"]))
    table.add_row("Embedding Dim", str(config_dict["n_embd"]))
    table.add_row("Max Sequence", str(config_dict["n_positions"]))
    table.add_row("Total Parameters", f"{total_params:,}")
    table.add_row("Trainable Parameters", f"{trainable:,}")
    console.print(table)

    return model


def train(device: str):
    """Main training function."""
    print_header()
    device = check_gpu()

    cfg = TRAINING_CONFIG

    # 1. Load tokenizer (we use GPT-2's tokenizer but our own model weights)
    console.print("\n[cyan]🔤 Loading GPT-2 tokenizer...[/cyan]")
    tokenizer = AutoTokenizer.from_pretrained("gpt2")
    tokenizer.pad_token = tokenizer.eos_token

    # 2. Load data
    sentences = load_data(cfg["data_path"])

    # 3. Tokenize
    tokenized_dataset = tokenize_data(sentences, tokenizer, cfg["max_seq_length"])

    # 4. Split train / eval
    split = int(len(tokenized_dataset) * cfg["train_split"])
    train_dataset = tokenized_dataset.select(range(split))
    eval_dataset = tokenized_dataset.select(range(split, len(tokenized_dataset)))

    console.print(f"\n[green]📊 Train: {len(train_dataset)} | Eval: {len(eval_dataset)}[/green]")

    # 5. Build model
    model = build_model(MODEL_CONFIG)
    model = model.to(device)

    # 6. Data collator
    data_collator = DataCollatorForLanguageModeling(
        tokenizer=tokenizer,
        mlm=False  # Causal LM (GPT-style)
    )

    # 7. Training arguments (GPU optimized)
    os.makedirs(cfg["output_dir"], exist_ok=True)

    training_args = TrainingArguments(
        output_dir=cfg["output_dir"],
        num_train_epochs=cfg["num_epochs"],
        per_device_train_batch_size=cfg["per_device_train_batch_size"],
        gradient_accumulation_steps=cfg["gradient_accumulation_steps"],
        learning_rate=cfg["learning_rate"],
        weight_decay=cfg["weight_decay"],
        warmup_steps=cfg["warmup_steps"],
        max_grad_norm=cfg["max_grad_norm"],
        fp16=cfg["fp16"] and (device == "cuda"),
        logging_steps=cfg["logging_steps"],
        save_steps=cfg["save_steps"],
        eval_steps=cfg["eval_steps"],
        evaluation_strategy="steps",
        save_strategy="steps",
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        dataloader_num_workers=cfg["dataloader_num_workers"],
        report_to="none",  # Disable wandb
        optim=cfg["optim"],
        logging_dir=os.path.join(cfg["output_dir"], "logs"),
    )

    # 8. Trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        tokenizer=tokenizer,
        data_collator=data_collator,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=3)],
    )

    # 9. Train!
    console.print("\n[bold green]🚀 Starting Training...[/bold green]")
    console.print("[dim]Press Ctrl+C to stop early and save checkpoint[/dim]\n")

    try:
        trainer.train()
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠️  Training interrupted. Saving checkpoint...[/yellow]")

    # 10. Save
    console.print("\n[cyan]💾 Saving trained model...[/cyan]")
    trainer.save_model(cfg["output_dir"])
    tokenizer.save_pretrained(cfg["output_dir"])

    console.print(Panel.fit(
        f"[bold green]✅ Training Complete![/bold green]\n"
        f"Model saved to: [cyan]{cfg['output_dir']}[/cyan]\n"
        f"You can now start the agent: [yellow]python -m uvicorn api.main:app --reload[/yellow]",
        border_style="green"
    ))

    # 11. Quick inference test
    console.print("\n[cyan]🧪 Testing model inference...[/cyan]")
    test_inference(model, tokenizer, device)


def test_inference(model, tokenizer, device):
    """Quick sanity check on the trained model."""
    prompts = ["AI is", "The future of", "Neural networks can"]

    for prompt in prompts:
        inputs = tokenizer(prompt, return_tensors="pt").to(device)
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=30,
                temperature=0.8,
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id,
            )
        result = tokenizer.decode(outputs[0], skip_special_tokens=True)
        console.print(f"  [dim]Prompt:[/dim] {prompt}")
        console.print(f"  [green]Output:[/green] {result}\n")


if __name__ == "__main__":
    train(device="cuda" if torch.cuda.is_available() else "cpu")
