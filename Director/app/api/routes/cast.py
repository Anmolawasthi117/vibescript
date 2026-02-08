"""
VibeScript Director - Cast/Character API Route
Character switching and management.
"""

import logging

from fastapi import APIRouter, HTTPException, status

from app.api.schemas import (
    CastSwitchRequest,
    CastSwitchResponse,
    CharacterListResponse,
    CharacterProfile,
    ErrorResponse,
)
from app.graph.orchestrator import orchestrator
from app.services.character import character_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1", tags=["Characters"])


@router.get(
    "/characters",
    response_model=CharacterListResponse,
    summary="List all characters",
    description="Get all available narrator characters."
)
async def list_characters():
    """Get list of all available narrator characters."""
    
    characters = character_service.get_all_characters()
    
    profiles = [
        CharacterProfile(
            id=char["id"],
            name=char["name"],
            description=char["description"],
            genre_affinity=char["genre_affinity"],
            language=char["language_pref"],
            sample_audio_url=None  # Could add sample audio in future
        )
        for char in characters
    ]
    
    return CharacterListResponse(
        characters=profiles,
        total=len(profiles)
    )


@router.get(
    "/characters/{character_id}",
    response_model=CharacterProfile,
    responses={404: {"model": ErrorResponse}},
    summary="Get character details",
    description="Get details for a specific narrator character."
)
async def get_character(character_id: str):
    """Get details for a specific character."""
    
    char = character_service.get_character(character_id)
    
    if not char:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Character '{character_id}' not found"
        )
    
    return CharacterProfile(
        id=char["id"],
        name=char["name"],
        description=char["description"],
        genre_affinity=char["genre_affinity"],
        language=char["language_pref"],
        sample_audio_url=None
    )


@router.post(
    "/cast-switch",
    response_model=CastSwitchResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse}
    },
    summary="Switch narrator character",
    description="""
    Switch the narrator character for a book mid-reading.
    
    This will:
    1. Update the book's assigned character
    2. Clear the prefetch buffer
    3. Optionally regenerate buffered pages with new voice
    
    All future page generations will use the new character's
    voice and personality.
    """
)
async def switch_cast(request: CastSwitchRequest):
    """Switch the narrator character for a book."""
    
    # Validate character
    char = character_service.get_character(request.character_id)
    if not char:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Character '{request.character_id}' not found"
        )
    
    try:
        result = await orchestrator.switch_character(
            book_id=request.book_id,
            character_id=request.character_id
        )
        
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get("error", "Switch failed")
            )
        
        # Determine voice engine
        voice_engine = "kokoro-tts"
        if char.get("language_pref", "en") != "en":
            voice_engine = "edge-tts"
        
        return CastSwitchResponse(
            success=True,
            book_id=request.book_id,
            new_character={
                "character_id": request.character_id,
                "name": char["name"],
                "voice_engine": voice_engine,
                "confidence": 1.0,
                "reason": "Manually selected"
            },
            pages_to_regenerate=3 if request.recalculate_buffer else 0,
            message=f"Narrator switched to {char['name']}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Cast switch failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
