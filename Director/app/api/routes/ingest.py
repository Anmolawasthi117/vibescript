"""
VibeScript Director - Ingestion API Route
PDF upload and analysis endpoint.
"""

import logging
import shutil
import tempfile
import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.api.schemas import IngestResponse, ErrorResponse
from app.graph.orchestrator import orchestrator
from app.services.character import character_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1", tags=["Ingestion"])


@router.post(
    "/ingest",
    response_model=IngestResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse}
    },
    summary="Upload and analyze a PDF",
    description="""
    Upload a PDF file for analysis and preparation.
    
    The Smart Librarian will:
    1. Extract all pages from the PDF
    2. Detect where the actual story begins (skipping copyright, index, etc.)
    3. Analyze the genre, mood, and themes
    4. Auto-select the best narrator character
    
    Returns the book ID and analysis results for further processing.
    """
)
async def ingest_pdf(
    file: UploadFile = File(..., description="PDF file to upload"),
    title_override: str | None = Form(None, description="Override detected title"),
    force_character: str | None = Form(None, description="Force specific character ID")
):
    """Process and analyze an uploaded PDF file."""
    
    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted"
        )
    
    # Validate character if forcing
    if force_character:
        char = character_service.get_character(force_character)
        if not char:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Character '{force_character}' not found"
            )
    
    try:
        # Save uploaded file to temp location
        temp_dir = Path(tempfile.mkdtemp())
        temp_file = temp_dir / f"{uuid.uuid4()}.pdf"
        
        with open(temp_file, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"Saved uploaded file to: {temp_file}")
        
        # Run ingestion pipeline
        result = await orchestrator.ingest_pdf(temp_file)
        
        # Override title if provided
        if title_override:
            result["title"] = title_override
        
        # Override character if forcing
        if force_character:
            char_data = character_service.get_character(force_character)
            voice_engine = "kokoro-tts"
            if char_data.get("language_pref", "en") != "en":
                voice_engine = "edge-tts"
            
            result["suggested_cast"] = {
                "character_id": force_character,
                "name": char_data.get("name"),
                "voice_engine": voice_engine,
                "confidence": 1.0,
                "reason": "Manually selected"
            }
            
            # Update in database
            await orchestrator.switch_character(result["book_id"], force_character)
        else:
            # Add character name to suggested_cast
            char = character_service.get_character(
                result["suggested_cast"]["character_id"]
            )
            if char:
                result["suggested_cast"]["name"] = char.get("name")
                result["suggested_cast"]["confidence"] = 0.8
                result["suggested_cast"]["reason"] = f"Best match for {result['vibe_report'].get('primary_genre', 'content')}"
        
        # Clean up temp file (original is copied to data/pdfs)
        try:
            shutil.rmtree(temp_dir)
        except Exception:
            pass
        
        return IngestResponse(**result)
        
    except Exception as e:
        logger.exception(f"Ingestion failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    finally:
        await file.close()
