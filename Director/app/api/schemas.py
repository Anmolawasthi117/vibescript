"""
VibeScript Director - API Schemas
Pydantic models for request/response validation.
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# === Ingestion Schemas ===

class VibeReport(BaseModel):
    """Analysis of book's genre, mood, and language."""
    
    primary_genre: str = Field(..., description="Main genre detected")
    secondary_genre: Optional[str] = Field(None, description="Secondary genre if mixed")
    mood: str = Field(..., description="Overall emotional tone")
    themes: list[str] = Field(default_factory=list, description="Key themes identified")
    language_ratio: dict[str, float] = Field(
        ..., description="Language distribution, e.g., {'en': 0.85, 'hi': 0.15}"
    )
    complexity: str = Field(..., description="Reading level: simple, moderate, complex")


class SuggestedCast(BaseModel):
    """Recommended narrator character for the book."""
    
    character_id: str
    name: str
    voice_engine: str = Field(..., description="kokoro-tts or edge-tts")
    confidence: float = Field(..., ge=0.0, le=1.0)
    reason: str


class IngestRequest(BaseModel):
    """Request body for PDF ingestion (additional metadata)."""
    
    title_override: Optional[str] = Field(None, description="Override detected title")
    force_character: Optional[str] = Field(None, description="Force specific character ID")


class IngestResponse(BaseModel):
    """Response after PDF ingestion and analysis."""
    
    book_id: str
    title: str
    total_pages: int
    start_page: int = Field(..., description="Page where story actually begins")
    vibe_report: VibeReport
    suggested_cast: SuggestedCast
    processing_time_ms: int


# === Page Generation Schemas ===

class WordTimestamp(BaseModel):
    """Single word timing for sync highlighting."""
    
    word: str
    start_ms: int
    end_ms: int


class PageRequest(BaseModel):
    """Optional request parameters for page generation."""
    
    regenerate: bool = Field(False, description="Force regenerate even if cached")
    skip_image: bool = Field(False, description="Skip image generation")
    skip_audio: bool = Field(False, description="Skip audio generation")


class PageResponse(BaseModel):
    """Complete page generation response."""
    
    book_id: str
    page_num: int
    
    # Text content
    text: str = Field(..., description="Original book text")
    narration: str = Field(..., description="Script with tone tags like [Sigh], [Shocked]")
    
    # Generated assets (optional - may fail or be skipped)
    image_url: Optional[str] = Field(None, description="Path to generated image")
    audio_url: Optional[str] = Field(None, description="Path to generated audio")
    
    # Synchronization
    bgm_mood: str = Field("peaceful", description="Current BGM mood")
    timestamps: dict[str, int] = Field(
        default_factory=dict, description="Word-to-millisecond mapping for highlighting"
    )
    
    # Metadata
    is_cached: bool = Field(False, description="Whether response was from cache")
    generation_time_ms: Optional[int] = Field(None, description="Time to generate if not cached")
    status: str = Field("completed", description="Generation status: completed, partial, failed")


class PageStreamChunk(BaseModel):
    """Single chunk for SSE audio streaming."""
    
    chunk_index: int
    total_chunks: int
    audio_base64: str
    words: list[WordTimestamp]
    is_final: bool = False


# === Cast Switch Schemas ===

class CastSwitchRequest(BaseModel):
    """Request to change narrator mid-book."""
    
    book_id: str
    character_id: str
    recalculate_buffer: bool = Field(
        True, description="Re-generate buffered pages with new voice"
    )


class CastSwitchResponse(BaseModel):
    """Response after cast switch."""
    
    success: bool
    book_id: str
    new_character: SuggestedCast
    pages_to_regenerate: int
    message: str


# === Character Schemas ===

class CharacterProfile(BaseModel):
    """Public character information."""
    
    id: str
    name: str
    description: str
    genre_affinity: list[str]
    language: str
    sample_audio_url: Optional[str] = None


class CharacterListResponse(BaseModel):
    """List of available characters."""
    
    characters: list[CharacterProfile]
    total: int


# === Session Schemas ===

class SessionInfo(BaseModel):
    """Current reading session information."""
    
    session_id: str
    book_id: str
    current_page: int
    total_pages: int
    character_id: str
    created_at: datetime


# === Health & Status Schemas ===

class ModelStatus(BaseModel):
    """Status of a single AI model."""
    
    name: str
    loaded: bool
    device: str
    memory_mb: Optional[float] = None


class HealthResponse(BaseModel):
    """API health check response."""
    
    status: str
    version: str
    models: list[ModelStatus]
    gpu_available: bool
    gpu_memory_free_mb: Optional[float] = None


# === Error Schemas ===

class ErrorResponse(BaseModel):
    """Standard error response."""
    
    error: str
    detail: Optional[str] = None
    code: str


class ValidationErrorDetail(BaseModel):
    """Validation error details."""
    
    loc: list[Any]
    msg: str
    type: str


class ValidationErrorResponse(BaseModel):
    """Validation error response."""
    
    detail: list[ValidationErrorDetail]
