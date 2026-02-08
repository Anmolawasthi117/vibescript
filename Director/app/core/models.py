"""
VibeScript Director - Database Models
SQLAlchemy ORM models for persistent storage.
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def generate_uuid() -> str:
    """Generate a unique UUID string."""
    return str(uuid.uuid4())


class Book(Base):
    """Stores ingested PDF metadata and analysis."""
    
    __tablename__ = "books"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    total_pages: Mapped[int] = mapped_column(Integer, nullable=False)
    start_page: Mapped[int] = mapped_column(Integer, default=1)
    
    # Vibe analysis results (JSON)
    vibe_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Selected character for narration
    character_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("characters.id"), nullable=True
    )
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    pages: Mapped[list["Page"]] = relationship(
        "Page", back_populates="book", cascade="all, delete-orphan"
    )
    world_facts: Mapped[list["WorldFact"]] = relationship(
        "WorldFact", back_populates="book", cascade="all, delete-orphan"
    )
    character: Mapped[Optional["Character"]] = relationship(
        "Character", back_populates="books"
    )


class Page(Base):
    """Stores per-page generated content."""
    
    __tablename__ = "pages"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    book_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("books.id"), nullable=False
    )
    page_num: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Original and processed text
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    narration: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Generated asset paths
    image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    audio_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # Mood and timing
    mood: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    bgm_mood: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    # Word timestamps for sync (JSON: {"word": start_ms})
    timestamps: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Image generation prompt
    image_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Status tracking
    status: Mapped[str] = mapped_column(String(20), default="pending")
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    # Relationships
    book: Mapped["Book"] = relationship("Book", back_populates="pages")

    class Config:
        """Unique constraint on book_id + page_num."""
        pass


class WorldFact(Base):
    """Narrative memory - key facts extracted from pages."""
    
    __tablename__ = "world_facts"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    book_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("books.id"), nullable=False
    )
    page_num: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Fact categorization
    fact_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # Types: "character", "location", "event", "object", "relationship"
    
    # The actual fact
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Importance score (1-10) for prioritizing in context
    importance: Mapped[int] = mapped_column(Integer, default=5)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    # Relationships
    book: Mapped["Book"] = relationship("Book", back_populates="world_facts")


class Character(Base):
    """Premium narrator personas."""
    
    __tablename__ = "characters"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Voice configuration
    voice_profile: Mapped[dict] = mapped_column(JSON, nullable=False)
    # Contains: pitch, speed, style, sample_audio_path
    
    # Personality for script generation
    tone_tags: Mapped[list] = mapped_column(JSON, nullable=False)
    # Example: ["dramatic", "mysterious", "warm"]
    
    # Ad-lib templates
    reactions: Mapped[dict] = mapped_column(JSON, nullable=False)
    # Example: {"twist": "Ae bhai, dekho ab ka hota hai!"}
    
    # Language preference
    language_pref: Mapped[str] = mapped_column(String(10), default="en")
    # "en" for Fish-Speech, "hi"/"pa"/etc for Indic TTS
    
    # Genre affinity (for auto-casting)
    genre_affinity: Mapped[list] = mapped_column(JSON, nullable=False)
    # Example: ["mystery", "thriller"]

    # Relationships
    books: Mapped[list["Book"]] = relationship(
        "Book", back_populates="character"
    )


class Session(Base):
    """User reading sessions for state persistence."""
    
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    book_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("books.id"), nullable=False
    )
    current_page: Mapped[int] = mapped_column(Integer, default=1)
    
    # Reading progress
    last_position: Mapped[int] = mapped_column(Integer, default=0)
    
    # Settings for this session
    settings: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
