# AGI Agent System 🧠

> A production-quality, multi-modal AI agent with memory, tools, planning, and a premium React UI.

## Architecture

```
User → React UI → FastAPI → Orchestrator (ReAct Loop)
                                  ↓
                    ┌─────────────┼─────────────┐
                  Brain        Memory          Tools
                (LLM Core)   (FAISS DB)   (Calculator/Search/Code)
                                  ↑
                              Planner
                           (Task Decomposition)
```

## Quick Start

### 1. Install Python dependencies
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements.txt
```

### 2. Configure environment
```bash
copy .env.example .env
# Edit .env — set OPENAI_API_KEY if you have one (optional)
```

### 3. (Optional) Train your custom mini-GPT
```bash
python training/train.py
```

### 4. Start the backend
```bash
uvicorn api.main:app --reload
```

### 5. Start the frontend
```bash
cd frontend
npm run dev
```

### 6. Open browser
- **Frontend**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs

---

## Features

| Feature | Description |
|---------|-------------|
| 🧠 Brain | Local mini-GPT or OpenAI API |
| 💾 Memory | FAISS vector DB — remembers everything |
| 🔧 Tools | Calculator, Web Search, Python Exec, File Reader |
| 📋 Planner | Breaks complex tasks into steps |
| 🔄 ReAct Loop | Think → Act → Observe → Repeat |
| 🔒 Security | Prompt injection detection, input sanitization |
| 🎨 UI | Dark glassmorphism with neural particle background |

## Hardware Requirements (Minimum)
- CPU: Any modern x64 processor
- RAM: 8 GB
- GPU: NVIDIA GTX 1050+ (4GB VRAM) ← optimized for yours
- Storage: 5 GB

## Tech Stack
- **AI**: PyTorch, Hugging Face Transformers
- **Memory**: FAISS, Sentence-Transformers
- **Backend**: FastAPI, Python 3.10+
- **Frontend**: React 18, Vite, Vanilla CSS
