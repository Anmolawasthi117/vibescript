# VibeScript Director - API Testing Guide

Complete guide for testing the VibeScript Director API using Postman or any HTTP client.

## Base URL

```
http://localhost:8000
```

## Quick Start

```bash
# Start the server
cd c:\Users\sir_anmol\Desktop\vibeScript\Director
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

---

## Endpoints

### 1. Health Check

**GET** `/health`

Check if the server is running and models are loaded.

```bash
curl http://localhost:8000/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "models": {
    "llm": "loaded",
    "image": "loaded",
    "tts": "loaded",
    "bgm": "loaded"
  }
}
```

---

### 2. Ingest PDF

**POST** `/v1/ingest`

Upload a PDF for analysis and processing.

**Headers:**
- `Content-Type: multipart/form-data`

**Body (form-data):**
| Key | Type | Required | Description |
|-----|------|----------|-------------|
| `file` | File | Yes | PDF file to upload |
| `title_override` | Text | No | Override detected title |
| `force_character` | Text | No | Force specific character ID |

**cURL:**
```bash
curl -X POST http://localhost:8000/v1/ingest \
  -F "file=@/path/to/your/book.pdf"
```

**Expected Response:**
```json
{
  "book_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "The Mystery Novel",
  "total_pages": 245,
  "start_page": 12,
  "vibe_report": {
    "primary_genre": "Mystery",
    "mood": "Suspenseful",
    "themes": ["detective", "crime", "investigation"],
    "language_ratio": {"en": 0.95, "hi": 0.05}
  },
  "suggested_cast": {
    "character_id": "vikram",
    "name": "Vikram the Detective",
    "voice_engine": "kokoro-tts",
    "confidence": 0.85,
    "reason": "Best match for Mystery content"
  }
}
```

---

### 3. Get Page Content

**GET** `/v1/page/{book_id}/{page_num}`

Get generated content for a specific page.

**Path Parameters:**
| Param | Type | Description |
|-------|------|-------------|
| `book_id` | UUID | Book ID from ingestion |
| `page_num` | Integer | Page number (1-indexed) |

**cURL:**
```bash
curl http://localhost:8000/v1/page/550e8400-e29b-41d4-a716-446655440000/1
```

**Expected Response:**
```json
{
  "page_num": 1,
  "text": "The night was dark and stormy...",
  "narration": "[Sigh] The night was dark and stormy. [Pause] I knew what was coming...",
  "image_url": "/cache/images/550e8400_p1.webp",
  "audio_url": "/cache/audio/550e8400_p1.wav",
  "bgm_mood": "tension",
  "timestamps": {
    "The": 0,
    "night": 150,
    "was": 280,
    "dark": 400
  }
}
```

---

### 4. Switch Character

**POST** `/v1/cast-switch`

Switch the narrator character for a book.

**Headers:**
- `Content-Type: application/json`

**Body:**
```json
{
  "book_id": "550e8400-e29b-41d4-a716-446655440000",
  "character_id": "riya"
}
```

**cURL:**
```bash
curl -X POST http://localhost:8000/v1/cast-switch \
  -H "Content-Type: application/json" \
  -d '{"book_id":"550e8400-e29b-41d4-a716-446655440000","character_id":"riya"}'
```

**Expected Response:**
```json
{
  "success": true,
  "character": {
    "id": "riya",
    "name": "Riya the Muse",
    "voice_engine": "kokoro-tts"
  }
}
```

---

### 5. Stream Audio (SSE)

**GET** `/v1/stream/{book_id}/{page_num}`

Server-Sent Events stream for real-time audio playback.

**cURL:**
```bash
curl -N http://localhost:8000/v1/stream/550e8400-e29b-41d4-a716-446655440000/1
```

**Event Types:**
```
event: audio_chunk
data: {"chunk_index": 0, "audio_base64": "UklGRi...", "words": [{"word": "The", "start_ms": 0}]}

event: audio_chunk
data: {"chunk_index": 1, "audio_base64": "...", "words": [{"word": "night", "start_ms": 150}]}

event: complete
data: {"total_chunks": 12, "duration_ms": 5400}
```

---

### 6. List Characters

**GET** `/v1/characters`

Get all available narrator characters.

**cURL:**
```bash
curl http://localhost:8000/v1/characters
```

**Expected Response:**
```json
{
  "characters": [
    {
      "id": "vikram",
      "name": "Vikram the Detective",
      "genre": "Mystery",
      "voice_style": "Deep, Measured",
      "sample_adlib": "Hmm... interesting..."
    },
    {
      "id": "riya",
      "name": "Riya the Muse",
      "genre": "Romance",
      "voice_style": "Warm, Dreamy",
      "sample_adlib": "Oh, how beautiful..."
    }
  ]
}
```

---

## Postman Collection

Import this JSON into Postman:

```json
{
  "info": {
    "name": "VibeScript Director API",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "variable": [
    {"key": "base_url", "value": "http://localhost:8000"},
    {"key": "book_id", "value": ""}
  ],
  "item": [
    {
      "name": "Health Check",
      "request": {
        "method": "GET",
        "url": "{{base_url}}/health"
      }
    },
    {
      "name": "Ingest PDF",
      "request": {
        "method": "POST",
        "url": "{{base_url}}/v1/ingest",
        "body": {
          "mode": "formdata",
          "formdata": [
            {"key": "file", "type": "file", "src": ""}
          ]
        }
      }
    },
    {
      "name": "Get Page",
      "request": {
        "method": "GET",
        "url": "{{base_url}}/v1/page/{{book_id}}/1"
      }
    },
    {
      "name": "Switch Character",
      "request": {
        "method": "POST",
        "url": "{{base_url}}/v1/cast-switch",
        "header": [
          {"key": "Content-Type", "value": "application/json"}
        ],
        "body": {
          "mode": "raw",
          "raw": "{\"book_id\": \"{{book_id}}\", \"character_id\": \"riya\"}"
        }
      }
    },
    {
      "name": "List Characters",
      "request": {
        "method": "GET",
        "url": "{{base_url}}/v1/characters"
      }
    }
  ]
}
```

---

## Testing Workflow

1. **Start Server** → Run health check
2. **Upload PDF** → Save `book_id` from response
3. **Get Page 1** → Verify image/audio URLs work
4. **Test Streaming** → Open SSE endpoint in browser
5. **Switch Character** → Verify voice changes

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `Model not loaded` | Wait for startup, check logs |
| `CUDA out of memory` | Reduce `IMAGE_STEPS` in `.env` |
| `TTS timeout` | Check internet for edge-tts |
| `PDF parsing failed` | Ensure PDF is text-based, not scanned |
