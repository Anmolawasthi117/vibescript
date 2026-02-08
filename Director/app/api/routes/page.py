"""
VibeScript Director - Page Generation API Route
Page content generation with caching and prefetch.
"""

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import FileResponse

from app.api.schemas import PageRequest, PageResponse, ErrorResponse
from app.config import get_settings
from app.graph.orchestrator import orchestrator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1", tags=["Generation"])
settings = get_settings()


@router.get(
    "/page/{book_id}/{page_num}",
    response_model=PageResponse,
    responses={
        404: {"model": ErrorResponse},
        500: {"model": ErrorResponse}
    },
    summary="Generate page content",
    description="""
    Generate or retrieve content for a specific page.
    
    The Director will:
    1. Check cache for pre-generated content
    2. If not cached, run the generation pipeline:
       - Generate narration script with tone tags
       - Extract narrative facts for consistency
       - Generate image and audio in parallel
    3. Start prefetching upcoming pages in background
    
    Returns text, narration, image URL, audio URL, and word timestamps.
    """
)
async def get_page(
    book_id: str,
    page_num: int,
    regenerate: bool = Query(False, description="Force regeneration"),
    skip_image: bool = Query(False, description="Skip image generation"),
    skip_audio: bool = Query(False, description="Skip audio generation")
):
    """Get generated content for a specific page."""
    
    if page_num < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page number must be >= 1"
        )
    
    try:
        # Generate or retrieve page
        result = await orchestrator.generate_page(
            book_id=book_id,
            page_num=page_num,
            force_regenerate=regenerate
        )
        
        if result.get("status") == "failed":
            error = result.get("error", "Generation failed")
            if "not found" in error.lower():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=error
                )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=error
            )
        
        return PageResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Page generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/audio/{book_id}/{page_num}",
    summary="Get page audio file",
    description="Stream the generated audio file for a page."
)
async def get_audio(book_id: str, page_num: int):
    """Get the audio file for a page."""
    
    audio_path = settings.cache_dir / "audio" / f"{book_id}_p{page_num}.mp3"
    
    if not audio_path.exists():
        # Try wav format
        audio_path = settings.cache_dir / "audio" / f"{book_id}_p{page_num}.wav"
    
    if not audio_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio not found. Generate the page first."
        )
    
    media_type = "audio/mpeg" if audio_path.suffix == ".mp3" else "audio/wav"
    
    return FileResponse(
        path=audio_path,
        media_type=media_type,
        filename=audio_path.name
    )


@router.get(
    "/image/{book_id}/{page_num}",
    summary="Get page image file",
    description="Get the generated image for a page."
)
async def get_image(book_id: str, page_num: int):
    """Get the image file for a page."""
    
    image_path = settings.cache_dir / "images" / f"{book_id}_p{page_num}.webp"
    
    if not image_path.exists():
        # Try other formats
        for ext in [".png", ".jpg", ".jpeg"]:
            alt_path = settings.cache_dir / "images" / f"{book_id}_p{page_num}{ext}"
            if alt_path.exists():
                image_path = alt_path
                break
    
    if not image_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not found. Generate the page first."
        )
    
    media_type = f"image/{image_path.suffix.lstrip('.')}"
    if image_path.suffix == ".jpg":
        media_type = "image/jpeg"
    
    return FileResponse(
        path=image_path,
        media_type=media_type,
        filename=image_path.name
    )


@router.get(
    "/bgm/{mood}",
    summary="Get BGM audio for mood",
    description="Get the background music audio for a specific mood."
)
async def get_bgm(mood: str):
    """Get BGM audio for a mood."""
    
    bgm_path = settings.cache_dir / "audio" / f"bgm_{mood}.wav"
    
    if not bgm_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"BGM for mood '{mood}' not found"
        )
    
    return FileResponse(
        path=bgm_path,
        media_type="audio/wav",
        filename=bgm_path.name
    )
