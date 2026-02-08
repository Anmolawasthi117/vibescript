# VibeScript

> **Transform PDFs into cinematic, AI-powered storytelling experiences**

VibeScript is a full-stack application that converts PDF books into immersive, multisensory experiences with AI-generated visuals, synchronized voice narration, dynamic background music, and karaoke-style text highlighting. Think of it as "Netflix for Books" — where every page becomes a cinematic scene.

![VibeScript Banner](https://img.shields.io/badge/AI-Powered-blue?style=for-the-badge) ![Python](https://img.shields.io/badge/Python-3.10+-green?style=for-the-badge) ![React](https://img.shields.io/badge/React-19-blue?style=for-the-badge) ![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

---

## 🎯 Vision

Reading should be an **experience**, not just words on a page. VibeScript reimagines storytelling by:

- **Visualizing** every scene with AI-generated artwork
- **Narrating** with character-specific voices and emotions
- **Synchronizing** text highlighting with audio (karaoke-style)
- **Enhancing** mood with adaptive background music
- **Streaming** everything in real-time for instant playback

Whether you're reading a mystery thriller, romance novel, or non-fiction guide, VibeScript adapts to the genre and creates a premium, cinematic experience.

---

## 🏗️ Architecture

VibeScript consists of two main components:

```mermaid
graph TB
    subgraph "Theater (Frontend)"
        A[React App] --> B[Upload PDF]
        B --> C[Library View]
        C --> D[Cinema Experience]
        D --> E[Image Display]
        D --> F[Audio Player]
        D --> G[Synchronized Subtitles]
        D --> H[Progress Controls]
    end
    
    subgraph "Director (Backend)"
        I[FastAPI Server] --> J[PDF Ingestion]
        J --> K[Vibe Analysis]
        K --> L[LangGraph Orchestrator]
        L --> M[Script Generation]
        L --> N[Image Generation]
        L --> O[Audio Synthesis]
        L --> P[Music Generation]
        M --> Q[Llama-3.2-3B]
        N --> R[SDXL Turbo]
        O --> S[Kokoro-TTS]
        P --> T[MusicGen]
    end
    
    A -->|HTTP/SSE| I
    D -->|Fetch Assets| I
    L -->|Streaming| A
    
    style A fill:#4a90e2
    style I fill:#e27a3f
    style L fill:#9b59b6
    style D fill:#2ecc71
```

### Data Flow

1. **Upload** → User uploads PDF to Theater
2. **Ingest** → Director parses PDF, detects story start, analyzes vibe
3. **Generate** → LangGraph orchestrates parallel AI generation:
   - Script rewriting (Llama-3.2-3B)
   - Scene images (SDXL Turbo)
   - Voice narration (Kokoro-TTS)
   - Background music (MusicGen)
4. **Stream** → Director streams audio with word-level timestamps via SSE
5. **Experience** → Theater displays synchronized visuals, audio, and text

---

## 📂 Project Structure

```
vibeScript/
├── Director/                 # Backend API (FastAPI + AI Models)
│   ├── app/
│   │   ├── api/routes/       # REST endpoints
│   │   ├── core/             # Database models
│   │   ├── engines/          # AI model wrappers
│   │   │   ├── llm.py        # Llama-3.2-3B (script generation)
│   │   │   ├── image_gen.py  # SDXL Turbo (scene images)
│   │   │   ├── tts.py        # Kokoro-TTS (voice narration)
│   │   │   └── bgm.py        # MusicGen (background music)
│   │   ├── graph/            # LangGraph orchestration
│   │   │   ├── nodes/        # Pipeline nodes (vibe-check, director, etc.)
│   │   │   └── orchestrator.py
│   │   └── services/         # PDF parsing, character management
│   ├── models/               # AI model weights (NOT in repo - see setup)
│   ├── cache/                # Generated images/audio
│   ├── data/                 # SQLite database
│   ├── requirements.txt
│   └── README.md             # Backend documentation
│
├── Theater/                  # Frontend (React + TypeScript)
│   ├── src/
│   │   ├── components/
│   │   │   ├── cinema/       # Theater experience UI
│   │   │   ├── library/      # Book management
│   │   │   └── ui/           # Reusable components
│   │   ├── hooks/            # Custom React hooks
│   │   ├── pages/            # Route pages
│   │   ├── store/            # Zustand state management
│   │   └── types/            # TypeScript definitions
│   ├── package.json
│   └── README.md             # Frontend documentation
│
└── README.md                 # This file
```

---

## 🚀 Quick Start

### Prerequisites

| Component | Requirement |
|-----------|-------------|
| **OS** | Windows 10/11, macOS, or Linux |
| **Python** | 3.10+ |
| **Node.js** | 18+ |
| **GPU** | NVIDIA RTX 3050 (4GB VRAM) or better (for image generation) |
| **RAM** | 16GB minimum |
| **Storage** | 10GB for AI models |

### 1. Clone Repository

```bash
git clone https://github.com/Anmolawasthi117/vibescript.git
cd vibescript
```

### 2. Setup Director (Backend)

```bash
cd Director

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env  # Windows
# cp .env.example .env  # macOS/Linux

# Download AI models (see Director/README.md for details)
# Models will be downloaded to Director/models/
```

**Important**: AI models are NOT included in this repository. See [Director/README.md](Director/README.md#model-download-instructions) for step-by-step download instructions.

### 3. Setup Theater (Frontend)

```bash
cd ../Theater

# Install dependencies
npm install

# Configure environment
copy .env.example .env  # Windows
# cp .env.example .env  # macOS/Linux

# Edit .env and set VITE_API_URL (defaults to http://localhost:8000)
```

### 4. Run the Application

**Terminal 1 - Start Director (Backend):**
```bash
cd Director
.\venv\Scripts\Activate.ps1  # Windows
# source venv/bin/activate    # macOS/Linux
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 - Start Theater (Frontend):**
```bash
cd Theater
npm run dev
```

**Access the app:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## 🎭 Features

### 🤖 AI-Powered Generation

- **Smart PDF Parsing** - Automatically detects story start, skips copyright/index pages
- **Vibe Analysis** - AI determines genre, mood, theme, and selects appropriate narrator
- **Scene Visualization** - SDXL Turbo generates high-quality images (512x768) in ~2-3 seconds
- **Voice Narration** - 12 premium character voices with unique personas
- **Background Music** - MusicGen creates mood-based ambient loops
- **Word-Level Sync** - Precise timestamps for karaoke-style highlighting

### 🎬 Cinema Experience

- **Ken Burns Effect** - Subtle pan/zoom animations on scene images
- **GSAP Animations** - Smooth word-by-word highlighting synchronized with audio
- **Glassmorphism UI** - Premium dark-mode design with backdrop blur
- **Keyboard Navigation** - Full control (Space = play/pause, ← → = navigate)
- **Predictive Prefetching** - Loads 3 pages ahead for instant transitions

### 🎙️ Narrator Characters

| Character | Genre | Voice Style |
|-----------|-------|-------------|
| **Vikram the Detective** | Mystery | Deep, Measured |
| **Riya the Muse** | Romance | Warm, Dreamy |
| **Arjun the Warrior** | Action | Bold, Intense |
| **Priya the Scholar** | Non-fiction | Clear, Authoritative |
| **Anjali Kissa-Go** | Drama | Expressive Hindi |
| **Sameer the Comedian** | Comedy | Witty, Playful |
| *...and 6 more* | | |

---

## 🛠️ Technology Stack

### Backend (Director)

- **Framework**: FastAPI 0.109
- **Orchestration**: LangGraph 0.0.55
- **LLM**: Llama-3.2-3B (GGUF, CPU)
- **Image Generation**: SDXL Turbo (GPU)
- **TTS**: Kokoro-TTS (English), edge-tts (multilingual)
- **Music**: MusicGen Small (CPU)
- **Database**: SQLite + SQLAlchemy
- **Streaming**: SSE (Server-Sent Events)

### Frontend (Theater)

- **Framework**: React 19 + TypeScript
- **Build Tool**: Vite 7
- **Styling**: Tailwind CSS 4
- **State Management**: Zustand 5
- **Data Fetching**: TanStack Query 5
- **Animations**: Framer Motion 12 + GSAP 3
- **Routing**: React Router 7

---

## 📖 Usage Example

1. **Upload a PDF** - Drag and drop your book into the Theater app
2. **Wait for Analysis** - Director analyzes the vibe and generates the first page (~10-15 seconds)
3. **Start Reading** - Click "Start Experience" to enter the cinema
4. **Enjoy** - Audio plays automatically, text highlights in sync, images display with Ken Burns effect
5. **Navigate** - Use arrow keys or on-screen controls to move between pages

---

## 🎨 Screenshots

*Coming soon - Add screenshots of:*
- Library view with uploaded books
- Cinema experience with synchronized text
- Vibe analysis report
- Character selection modal

---

## 🔧 Configuration

### Director (.env)

```env
# Image Generation
IMAGE_STEPS=4              # Lower = faster (2-8 recommended)
IMAGE_WIDTH=512
IMAGE_HEIGHT=768

# LLM
LLM_CONTEXT_LENGTH=4096
LLM_N_THREADS=8

# Prefetch
PREFETCH_PAGES=3           # Pages to load ahead
```

### Theater (.env)

```env
VITE_API_URL=http://localhost:8000
```

---

## 📊 Performance

| Operation | Time | Device |
|-----------|------|--------|
| PDF Ingestion | ~5-10s | CPU |
| Vibe Analysis | ~3-5s | CPU |
| Image Generation | ~2-3s | GPU (RTX 3050) |
| TTS Synthesis | ~1-2s | CPU |
| BGM Generation | ~5s (cached) | CPU |
| Page Prefetch | Instant | - |

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [Meta AI](https://github.com/facebookresearch/audiocraft) - MusicGen
- [Hexgrad](https://huggingface.co/hexgrad/Kokoro-82M) - Kokoro-TTS
- [Stability AI](https://huggingface.co/stabilityai/sdxl-turbo) - SDXL Turbo
- [Unsloth](https://huggingface.co/unsloth) - Llama GGUF quantization
- [LangChain](https://github.com/langchain-ai/langgraph) - LangGraph orchestration

---

## 📧 Contact

For questions, issues, or feedback:
- **GitHub Issues**: [Create an issue](https://github.com/Anmolawasthi117/vibescript/issues)
- **Repository**: [github.com/Anmolawasthi117/vibescript](https://github.com/Anmolawasthi117/vibescript)

---

<div align="center">
  <strong>Made with ❤️ for book lovers and AI enthusiasts</strong>
</div>
