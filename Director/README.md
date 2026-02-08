# VibeScript Director

> The AI orchestrator that transforms PDFs into cinematic, multisensory experiences with synchronized visuals, voice, and music.

## 🚀 Features

- **Smart PDF Ingestion** - Automatically detects story start, skips copyright/index pages
- **Vibe Analysis** - AI-powered genre, mood, and theme detection
- **Scene Generation** - High-quality images with SDXL Turbo (GPU-accelerated)
- **Voice Narration** - Kokoro-TTS for English, edge-tts for 100+ languages
- **Background Music** - MusicGen for mood-based ambient loops
- **12 Premium Narrators** - Unique character personas for different genres
- **Word-Level Sync** - Precise timestamps for karaoke-style highlighting
- **Streaming Audio** - Real-time SSE for instant playback
- **LangGraph Orchestration** - Intelligent pipeline with parallel processing

---

## 🎬 AI Pipeline Flow

The Director uses LangGraph to orchestrate a sophisticated AI pipeline:

```mermaid
graph TB
    Start([PDF Upload]) --> Ingest[PDF Ingestion Node]
    Ingest --> Parse[Extract Text & Metadata]
    Parse --> VibeCheck[Vibe Check Node]
    
    VibeCheck --> Analyze[AI Analysis]
    Analyze --> Genre[Detect Genre]
    Analyze --> Mood[Detect Mood]
    Analyze --> Theme[Detect Theme]
    
    Genre --> AutoCast[Auto-Cast Narrator]
    Mood --> AutoCast
    Theme --> AutoCast
    
    AutoCast --> Director[Director Node]
    
    Director --> Parallel{Parallel Generation}
    
    Parallel --> Script[Script Rewriting]
    Parallel --> Image[Image Generation]
    Parallel --> Audio[Audio Synthesis]
    Parallel --> BGM[Music Generation]
    
    Script --> LLM[Llama-3.2-3B]
    Image --> SDXL[SDXL Turbo GPU]
    Audio --> TTS[Kokoro-TTS / edge-tts]
    BGM --> MusicGen[MusicGen Small]
    
    LLM --> Dispatcher[Dispatcher Node]
    SDXL --> Dispatcher
    TTS --> Dispatcher
    MusicGen --> Dispatcher
    
    Dispatcher --> Cache[Save to Cache]
    Cache --> Stream[SSE Streaming]
    Stream --> End([Theater Frontend])
    
    style Start fill:#4a90e2
    style VibeCheck fill:#9b59b6
    style Director fill:#e27a3f
    style Parallel fill:#2ecc71
    style End fill:#4a90e2
```

### Pipeline Stages

1. **Ingestion** - PDF parsing with PyMuPDF, story detection, page extraction
2. **Vibe Check** - LLM analyzes first pages to determine genre/mood/theme
3. **Auto-Cast** - Selects appropriate narrator based on vibe analysis
4. **Director** - Orchestrates parallel generation for each page
5. **Parallel Generation**:
   - **Script**: Rewrites text for narration (Llama-3.2-3B)
   - **Image**: Generates scene visualization (SDXL Turbo)
   - **Audio**: Synthesizes voice with word timestamps (Kokoro-TTS)
   - **BGM**: Creates mood-based background music (MusicGen)
6. **Dispatcher** - Combines all assets and saves to cache
7. **Streaming** - Delivers audio via SSE with real-time playback

---

## 📂 Detailed Folder Structure

```
Director/
├── app/
│   ├── main.py                    # FastAPI application entry point
│   ├── config.py                  # Environment configuration & settings
│   │
│   ├── api/                       # REST API layer
│   │   ├── routes/
│   │   │   ├── ingest.py          # POST /v1/ingest - PDF upload
│   │   │   ├── page.py            # GET /v1/page/{book_id}/{page_num}
│   │   │   ├── stream.py          # GET /v1/stream/{book_id}/{page_num} (SSE)
│   │   │   └── cast.py            # POST /v1/cast-switch
│   │   └── schemas.py             # Pydantic request/response models
│   │
│   ├── core/                      # Database layer
│   │   ├── database.py            # SQLAlchemy setup & session management
│   │   └── models.py              # Book, Page, Character ORM models
│   │
│   ├── engines/                   # AI model wrappers
│   │   ├── llm.py                 # Llama-3.2-3B (llama-cpp-python)
│   │   ├── image_gen.py           # SDXL Turbo (diffusers + torch)
│   │   ├── tts.py                 # Kokoro-TTS + edge-tts
│   │   ├── bgm.py                 # MusicGen (audiocraft)
│   │   └── model_manager.py       # Centralized model loading/unloading
│   │
│   ├── graph/                     # LangGraph orchestration
│   │   ├── orchestrator.py        # Main graph definition
│   │   ├── state.py               # Graph state schema
│   │   └── nodes/                 # Pipeline nodes
│   │       ├── ingest.py          # PDF ingestion node
│   │       ├── vibe_check.py      # Vibe analysis node
│   │       ├── director.py        # Generation orchestration node
│   │       └── dispatcher.py      # Asset combination node
│   │
│   ├── services/                  # Business logic
│   │   ├── pdf_parser.py          # PDF text extraction & story detection
│   │   ├── character.py           # Narrator character management
│   │   └── prefetch.py            # Page prefetching logic
│   │
│   └── utils/                     # Utilities
│       ├── audio.py               # Audio processing helpers
│       └── image.py               # Image processing helpers
│
├── models/                        # AI model weights (NOT in repo)
│   ├── llama/                     # Llama-3.2-3B GGUF files
│   ├── z-image-turbo/             # SDXL Turbo checkpoint (auto-downloaded)
│   └── hf_cache/                  # Hugging Face cache
│
├── cache/                         # Generated assets (NOT in repo)
│   ├── images/                    # Scene images (WebP format)
│   └── audio/                     # Narration audio (WAV format)
│
├── data/                          # Application data (NOT in repo)
│   ├── pdfs/                      # Uploaded PDF files
│   └── vibescript.db              # SQLite database
│
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment template
├── .gitignore                     # Git ignore rules
├── README.md                      # This file
└── POSTMAN_TESTING.md             # API testing guide
```

---

## 📦 System Requirements

| Component | Requirement |
|-----------|-------------|
| **OS** | Windows 10/11, macOS, or Linux |
| **CPU** | Intel i5 13th Gen or equivalent |
| **RAM** | 16GB minimum (32GB recommended) |
| **GPU** | NVIDIA RTX 3050 (4GB VRAM) or better |
| **Python** | 3.10+ |
| **Storage** | 10GB for AI models |
| **CUDA** | 11.8+ (for GPU acceleration) |

---

## 🛠️ Installation

### 1. Clone & Setup Environment

```bash
cd Director
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: If you have a CUDA-compatible GPU, ensure you install the correct PyTorch version:

```bash
# For CUDA 11.8
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 3. Configure Environment

```bash
# Windows:
copy .env.example .env
# macOS/Linux:
cp .env.example .env
```

Edit `.env` to customize settings (optional - defaults work for most setups).

---

## 📥 Model Download Instructions

**IMPORTANT**: AI models are NOT included in this repository to keep it lightweight. Follow these steps to download them locally.

### 1. Llama-3.2-3B (Required)

**Size**: ~2GB | **Device**: CPU

This model powers script generation and vibe analysis.

**Option A: Automatic Download (Recommended)**

```bash
# Create models directory
mkdir -p models/llama

# Download using huggingface-cli
huggingface-cli download unsloth/Llama-3.2-3B-Instruct-GGUF \
  Llama-3.2-3B-Instruct-Q4_K_M.gguf \
  --local-dir models/llama
```

**Option B: Manual Download**

1. Visit: https://huggingface.co/unsloth/Llama-3.2-3B-Instruct-GGUF
2. Download `Llama-3.2-3B-Instruct-Q4_K_M.gguf` (~2GB)
3. Place in `Director/models/llama/Llama-3.2-3B-Instruct-Q4_K_M.gguf`

**Verify**:
```bash
ls models/llama/Llama-3.2-3B-Instruct-Q4_K_M.gguf
```

---

### 2. SDXL Turbo (Auto-Downloads)

**Size**: ~7GB | **Device**: GPU

This model generates scene images. It will **auto-download** on first use.

**Manual Pre-download (Optional)**:

```bash
# Pre-download to avoid waiting on first run
python -c "from diffusers import AutoPipelineForText2Image; AutoPipelineForText2Image.from_pretrained('stabilityai/sdxl-turbo', cache_dir='models/hf_cache')"
```

**Location**: `models/hf_cache/` (managed by Hugging Face)

---

### 3. Kokoro-TTS (Auto-Downloads)

**Size**: ~82MB | **Device**: CPU

This model synthesizes English voice narration. It will **auto-download** on first use.

**Manual Pre-download (Optional)**:

```bash
# Pre-download Kokoro-TTS
python -c "from transformers import AutoModel; AutoModel.from_pretrained('hexgrad/Kokoro-82M', cache_dir='models/hf_cache')"
```

---

### 4. MusicGen Small (Auto-Downloads)

**Size**: ~300MB | **Device**: CPU

This model generates background music. It will **auto-download** on first use.

**Manual Pre-download (Optional)**:

```bash
# Pre-download MusicGen
python -c "from audiocraft.models import MusicGen; MusicGen.get_pretrained('facebook/musicgen-small', cache_dir='models/hf_cache')"
```

---

### Verify Model Setup

Run the health check to verify all models are accessible:

```bash
uvicorn app.main:app --reload --port 8000
```

Then visit: http://localhost:8000/health

You should see:
```json
{
  "status": "healthy",
  "models": [
    {"name": "llm", "loaded": false, "device": "cpu"},
    {"name": "image_gen", "loaded": false, "device": "cuda"},
    {"name": "tts", "loaded": false, "device": "cpu"},
    {"name": "bgm", "loaded": false, "device": "cpu"}
  ]
}
```

Models load on-demand during first use.

---

## 🚀 Quick Start

### Start the Server

```bash
.\venv\Scripts\Activate.ps1  # Windows
# source venv/bin/activate   # macOS/Linux

uvicorn app.main:app --reload --port 8000
```

**Server will be available at**: http://localhost:8000

### Test Health Endpoint

```bash
curl http://localhost:8000/health
```

### Upload a PDF

```bash
curl -X POST http://localhost:8000/v1/ingest \
  -F "file=@your_book.pdf"
```

**Response**:
```json
{
  "book_id": "abc123",
  "title": "Your Book Title",
  "total_pages": 250,
  "vibe": {
    "genre": "mystery",
    "mood": "suspenseful",
    "theme": "detective investigation"
  }
}
```

### Get Page Content

```bash
curl http://localhost:8000/v1/page/abc123/1
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Server health check & model status |
| `POST` | `/v1/ingest` | Upload PDF and analyze vibe |
| `GET` | `/v1/page/{book_id}/{page_num}` | Get generated page content |
| `POST` | `/v1/cast-switch` | Change narrator character |
| `GET` | `/v1/stream/{book_id}/{page_num}` | SSE audio streaming with timestamps |
| `GET` | `/v1/characters` | List available narrator characters |

See [POSTMAN_TESTING.md](POSTMAN_TESTING.md) for detailed API documentation.

---

## 🤖 AI Models

| Model | Purpose | Device | Size | Auto-Download |
|-------|---------|--------|------|---------------|
| **Llama-3.2-3B** | Script generation, vibe analysis | CPU | 2GB | ❌ Manual |
| **SDXL Turbo** | Scene image generation | GPU | 7GB | ✅ Yes |
| **Kokoro-TTS** | English voice synthesis | CPU | 82MB | ✅ Yes |
| **MusicGen Small** | Background music generation | CPU | 300MB | ✅ Yes |
| **edge-tts** | Hindi/multilingual TTS | Cloud | - | ✅ Yes |

---

## 🎭 Narrator Characters

| ID | Name | Genre | Voice | Language |
|----|------|-------|-------|----------|
| `vikram` | Vikram the Detective | Mystery | Deep, Measured | English |
| `riya` | Riya the Muse | Romance | Warm, Dreamy | English |
| `arjun` | Arjun the Warrior | Action | Bold, Intense | English |
| `priya` | Priya the Scholar | Non-fiction | Clear, Authoritative | English |
| `anjali` | Anjali Kissa-Go | Drama | Expressive | Hindi |
| `sameer` | Sameer the Comedian | Comedy | Witty, Playful | English |
| `maya` | Maya the Mystic | Fantasy | Ethereal, Mysterious | English |
| `rohan` | Rohan the Bard | Historical | Eloquent, Theatrical | English |
| `neha` | Neha the Storyteller | Children's | Gentle, Animated | English |
| `karan` | Karan the Narrator | General | Neutral, Professional | English |
| `zara` | Zara the Poet | Poetry | Lyrical, Emotional | English |
| `dev` | Dev the Guide | Self-Help | Motivational, Calm | English |

---

## ⚡ Performance

| Operation | Time | Device | Notes |
|-----------|------|--------|-------|
| **PDF Ingestion** | ~5-10s | CPU | Depends on PDF size |
| **Vibe Analysis** | ~3-5s | CPU | First 3 pages analyzed |
| **Image Generation** | ~2-3s | GPU | RTX 3050 4GB VRAM |
| **TTS Synthesis** | ~1-2s | CPU | Per paragraph |
| **BGM Generation** | ~5s | CPU | Cached after first use |
| **Page Prefetch** | Instant | - | 3 pages ahead |

---

## 🔧 Configuration

Key settings in `.env`:

```env
# === Server ===
HOST=0.0.0.0
PORT=8000
DEBUG=true

# === Image Generation ===
IMAGE_STEPS=4              # Lower = faster (2-8 recommended)
IMAGE_WIDTH=512
IMAGE_HEIGHT=768
IMAGE_GUIDANCE_SCALE=0.0   # SDXL Turbo requires 0.0

# === LLM ===
LLM_MODEL_PATH=models/llama/Llama-3.2-3B-Instruct-Q4_K_M.gguf
LLM_CONTEXT_LENGTH=4096
LLM_N_THREADS=8            # Adjust based on CPU cores

# === Prefetch ===
PREFETCH_PAGES=3           # Pages to load ahead

# === Paths ===
CACHE_DIR=cache
DATA_DIR=data
MODELS_DIR=models
```

---

## 🐛 Troubleshooting

### Issue: "Model file not found"

**Solution**: Ensure Llama-3.2-3B is downloaded to `models/llama/`. See [Model Download Instructions](#-model-download-instructions).

### Issue: "CUDA out of memory"

**Solution**: Reduce image generation steps or resolution in `.env`:
```env
IMAGE_STEPS=2
IMAGE_WIDTH=512
IMAGE_HEIGHT=512
```

### Issue: "PDF ingestion fails"

**Solution**: Ensure PDF is not password-protected and contains extractable text (not scanned images).

### Issue: "Audio not streaming"

**Solution**: Check that the frontend `VITE_API_URL` matches the Director server URL.

### Issue: "Slow generation"

**Solution**:
- Ensure GPU is being used for image generation (check `/health` endpoint)
- Increase `LLM_N_THREADS` to match your CPU core count
- Reduce `IMAGE_STEPS` to 2-3 for faster generation

---

## 📝 License

MIT License - See LICENSE for details.

---

## 🙏 Acknowledgments

- [Meta AI](https://github.com/facebookresearch/audiocraft) - MusicGen
- [Hexgrad](https://huggingface.co/hexgrad/Kokoro-82M) - Kokoro-TTS
- [Stability AI](https://huggingface.co/stabilityai/sdxl-turbo) - SDXL Turbo
- [Unsloth](https://huggingface.co/unsloth) - Llama GGUF quantization
- [LangChain](https://github.com/langchain-ai/langgraph) - LangGraph orchestration

---

<div align="center">
  <strong>Part of the VibeScript Project</strong><br>
  See <a href="../README.md">main README</a> for full project documentation
</div>
