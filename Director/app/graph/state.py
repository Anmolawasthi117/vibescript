"""
VibeScript Director - LangGraph State Definitions
Typed state for graph orchestration.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from typing_extensions import TypedDict


class GenerationStatus(str, Enum):
    """Status of generation pipeline."""
    
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CACHED = "cached"


class MoodType(str, Enum):
    """BGM mood categories."""
    
    PEACEFUL = "peaceful"
    TENSION = "tension"
    ACTION = "action"
    ROMANTIC = "romantic"
    MYSTERIOUS = "mysterious"
    MELANCHOLY = "melancholy"
    TRIUMPHANT = "triumphant"
    COMEDIC = "comedic"


# === Ingestion Graph State ===

class IngestionState(TypedDict, total=False):
    """State for PDF ingestion pipeline."""
    
    # Input
    file_path: str
    file_hash: str
    
    # Extraction
    raw_pages: list[str]  # Full text of each page
    total_pages: int
    
    # Librarian analysis
    scan_pages: list[str]  # First 15 pages for fast-scan
    story_start_page: int  # Where actual story begins
    noise_pages: list[int]  # Copyright, index, foreword pages
    
    # Vibe analysis
    detected_title: str
    vibe_analysis: dict[str, Any]  # Genre, mood, themes
    language_ratio: dict[str, float]  # Language distribution
    
    # Character selection
    selected_character_id: str
    voice_engine: str  # "fish-speech" or "indic-parler-tts"
    
    # Output
    book_id: str
    processing_time_ms: int
    errors: list[str]


# === Generation Graph State ===

class GenerationState(TypedDict, total=False):
    """State for page generation pipeline."""
    
    # Context
    book_id: str
    page_num: int
    character_id: str
    
    # Text processing
    raw_text: str
    parsed_markdown: str
    narration_script: str  # With tone tags
    
    # World memory
    world_facts: list[dict[str, Any]]  # Running narrative memory
    new_facts: list[dict[str, Any]]  # Facts extracted from this page
    
    # Visual context for consistency
    visual_context: dict[str, str]  # style and character visuals
    
    # Image generation
    image_prompt: str
    style_modifiers: list[str]
    image_path: Optional[str]
    image_status: GenerationStatus
    
    # Audio generation
    audio_segments: list[dict[str, Any]]  # Segments with timing
    audio_path: Optional[str]
    audio_status: GenerationStatus
    word_timestamps: dict[str, int]  # Word -> start_ms
    
    # BGM
    current_mood: MoodType
    previous_mood: Optional[MoodType]
    mood_shift_detected: bool
    bgm_path: Optional[str]
    
    # Output
    status: GenerationStatus
    is_cached: bool
    generation_time_ms: int
    errors: list[str]


# === Character State ===

@dataclass
class CharacterContext:
    """Character persona context for script generation."""
    
    id: str
    name: str
    tone_tags: list[str]
    reactions: dict[str, str]
    voice_style: str
    language: str
    
    # Computed fields
    system_prompt: str = ""
    
    def build_system_prompt(self) -> str:
        """Build the LLM system prompt for this character."""
        tone_str = ", ".join(self.tone_tags)
        self.system_prompt = f"""You are {self.name}, a narrator with the following qualities:
- Tone: {tone_str}
- Voice Style: {self.voice_style}
- Language: {self.language}

When narrating, you should:
1. Add emotional tone tags like [Sigh], [Shocked], [Whisper], [Excited] at appropriate moments
2. Include your signature reactions when story events match triggers
3. Maintain consistency with your personality throughout
4. Keep the narration engaging and immersive

Your signature reactions:
{chr(10).join(f'- When {trigger}: "{reaction}"' for trigger, reaction in self.reactions.items())}
"""
        return self.system_prompt


# === Prefetch State ===

@dataclass
class PrefetchJob:
    """Single prefetch job for background generation."""
    
    book_id: str
    page_num: int
    priority: int  # Lower = higher priority
    status: GenerationStatus = GenerationStatus.PENDING
    
    def __lt__(self, other: "PrefetchJob") -> bool:
        """Compare for priority queue ordering."""
        return self.priority < other.priority


@dataclass
class PrefetchState:
    """State for the prefetch buffer system."""
    
    current_page: int
    buffer_size: int = 3
    jobs: list[PrefetchJob] = field(default_factory=list)
    completed: dict[int, bool] = field(default_factory=dict)
    
    def get_next_pages(self) -> list[int]:
        """Get list of pages to prefetch."""
        return [
            self.current_page + i + 1
            for i in range(self.buffer_size)
        ]
    
    def update_current(self, page: int) -> None:
        """Update current page and refresh job queue."""
        self.current_page = page
        self.jobs = [
            PrefetchJob(
                book_id="",  # Set by caller
                page_num=p,
                priority=i
            )
            for i, p in enumerate(self.get_next_pages())
            if p not in self.completed
        ]
