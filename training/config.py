"""
Mini-GPT Architecture Configuration
Optimized for GTX 1050 Ti (4GB VRAM)
"""

# ============================================================
# MODEL ARCHITECTURE (Your Custom Mini-GPT)
# ============================================================
MODEL_CONFIG = {
    "vocab_size": 50257,        # GPT-2 tokenizer vocab size
    "n_positions": 256,         # Max sequence length (256 tokens)
    "n_embd": 256,              # Embedding dimensions
    "n_layer": 6,               # Transformer layers (6 = good balance)
    "n_head": 8,                # Attention heads (must divide n_embd)
    "n_inner": 1024,            # Feed-forward hidden size (4x n_embd)
    "activation_function": "gelu",
    "resid_pdrop": 0.1,         # Residual dropout
    "embd_pdrop": 0.1,          # Embedding dropout
    "attn_pdrop": 0.1,          # Attention dropout
    "layer_norm_epsilon": 1e-5,
    "initializer_range": 0.02,
}

# ============================================================
# TRAINING HYPERPARAMETERS (GTX 1050 Ti optimized)
# ============================================================
TRAINING_CONFIG = {
    # Data
    "data_path": "training/data/data.txt",
    "max_seq_length": 256,
    "train_split": 0.9,

    # Training
    "num_epochs": 5,
    "per_device_train_batch_size": 1,    # 1050 Ti = 4GB, keep small
    "gradient_accumulation_steps": 8,    # Effective batch = 8
    "learning_rate": 5e-4,
    "weight_decay": 0.01,
    "warmup_steps": 100,
    "max_grad_norm": 1.0,

    # Memory optimization
    "fp16": True,               # Half precision (saves VRAM)
    "dataloader_num_workers": 0, # Windows compatibility

    # Checkpointing
    "save_steps": 500,
    "logging_steps": 50,
    "eval_steps": 500,
    "output_dir": "training/model",

    # Optimizer
    "optim": "adamw_torch",
}

# ============================================================
# INFERENCE CONFIG
# ============================================================
INFERENCE_CONFIG = {
    "max_new_tokens": 200,
    "temperature": 0.8,
    "top_p": 0.95,
    "top_k": 50,
    "repetition_penalty": 1.1,
    "do_sample": True,
}
