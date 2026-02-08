"""
VibeScript Director - Streaming API Route
Server-Sent Events for real-time audio streaming.
"""

import asyncio
import base64
import json
import logging
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException, status
from sse_starlette.sse import EventSourceResponse

from app.api.schemas import ErrorResponse, PageStreamChunk
from app.engines.tts import tts_engine
from app.graph.orchestrator import orchestrator
from app.services.character import character_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1", tags=["Streaming"])


async def audio_stream_generator(
    book_id: str,
    page_num: int,
    character_id: str
) -> AsyncGenerator[str, None]:
    """
    Generate audio stream chunks with word timing.
    
    Yields Server-Sent Events with audio data and timestamps
    for real-time playback with word highlighting.
    """
    try:
        # Get the page content
        page_result = await orchestrator.generate_page(book_id, page_num)
        
        if page_result.get("status") == "failed":
            yield json.dumps({
                "event": "error",
                "data": {"error": page_result.get("error", "Generation failed")}
            })
            return
        
        narration = page_result.get("narration", "")
        
        if not narration:
            yield json.dumps({
                "event": "error",
                "data": {"error": "No narration available"}
            })
            return
        
        # Get voice config
        char = character_service.get_character(character_id)
        voice_config = char.get("voice_profile", {}) if char else {}
        
        # Stream audio chunks
        chunk_index = 0
        
        async for chunk_data in tts_engine.synthesize_streaming(
            text=narration,
            voice_config=voice_config
        ):
            # Encode audio to base64
            audio_bytes = chunk_data.get("audio_bytes", b"")
            audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
            
            # Build chunk response
            chunk = {
                "chunk_index": chunk_data.get("chunk_index", chunk_index),
                "total_chunks": -1,  # Unknown until final
                "audio_base64": audio_b64,
                "words": chunk_data.get("words", []),
                "is_final": chunk_data.get("is_final", False)
            }
            
            yield f"data: {json.dumps(chunk)}\n\n"
            chunk_index += 1
            
            # Small delay to prevent overwhelming client
            await asyncio.sleep(0.01)
        
        # Send completion event
        yield f"event: complete\ndata: {json.dumps({'status': 'completed'})}\n\n"
        
    except Exception as e:
        logger.exception(f"Streaming failed: {e}")
        yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"


@router.get(
    "/stream/{book_id}/{page_num}",
    summary="Stream page audio with word timing",
    description="""
    Stream audio generation in real-time using Server-Sent Events.
    
    Each event contains:
    - `chunk_index`: Sequence number
    - `audio_base64`: Base64-encoded audio chunk
    - `words`: List of words in this chunk with timing
    - `is_final`: Whether this is the last chunk
    
    Use this for:
    1. Progressive audio playback (start playing before full generation)
    2. Real-time word highlighting synchronized with audio
    3. Lower time-to-first-audio latency
    
    Example frontend usage:
    ```javascript
    const events = new EventSource('/v1/stream/book123/1');
    events.onmessage = (e) => {
        const chunk = JSON.parse(e.data);
        audioPlayer.appendChunk(chunk.audio_base64);
        highlightWords(chunk.words);
    };
    ```
    """
)
async def stream_audio(book_id: str, page_num: int):
    """Stream audio with word timing via SSE."""
    
    if page_num < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page number must be >= 1"
        )
    
    # Get book data to find character
    book_data = await orchestrator._get_book_data(book_id)
    if not book_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    
    character_id = book_data.get("character_id", "raj")
    
    return EventSourceResponse(
        audio_stream_generator(book_id, page_num, character_id),
        media_type="text/event-stream"
    )


@router.get(
    "/stream/status/{book_id}",
    summary="Get streaming status",
    description="Check if streaming is available for a book."
)
async def stream_status(book_id: str):
    """Check streaming availability for a book."""
    
    book_data = await orchestrator._get_book_data(book_id)
    
    if not book_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    
    return {
        "book_id": book_id,
        "streaming_available": True,
        "character_id": book_data.get("character_id"),
        "total_pages": book_data.get("total_pages", 0)
    }
