"""
VibeScript Director - Vibe Check Graph Node
Genre, mood, and theme analysis.
"""

import logging
from typing import Any

from app.engines.llm import llm_engine
from app.graph.state import IngestionState
from app.services.character import character_service

logger = logging.getLogger(__name__)


async def vibe_check_node(state: IngestionState) -> IngestionState:
    """
    Vibe Check node: Analyze the book's genre, mood, and themes.
    
    Uses the LLM to analyze sample text and determine:
    - Primary and secondary genre
    - Overall mood/tone
    - Key themes
    - Reading complexity
    
    Args:
        state: Current ingestion state with parsed pages
        
    Returns:
        Updated state with vibe analysis
    """
    logger.info("Running vibe check analysis")
    
    try:
        # Get sample text from story start (first 3 story pages)
        start_page = state.get("story_start_page", 0)
        raw_pages = state.get("raw_pages", [])
        
        sample_pages = raw_pages[start_page:start_page + 3]
        sample_text = "\n\n".join(sample_pages)[:4000]  # Limit for LLM context
        
        # Analyze with LLM
        vibe_result = llm_engine.analyze_vibe(sample_text)
        
        # Combine with existing data
        vibe_analysis = {
            "primary_genre": vibe_result.get("primary_genre", "Unknown"),
            "secondary_genre": vibe_result.get("secondary_genre"),
            "mood": vibe_result.get("mood", "Neutral"),
            "themes": vibe_result.get("themes", []),
            "complexity": vibe_result.get("complexity", "moderate"),
            "visual_style": vibe_result.get("visual_style"),
            "character_visuals": vibe_result.get("character_visuals"),
            "language_ratio": state.get("language_ratio", {"en": 1.0})
        }
        
        logger.info(f"Vibe analysis: {vibe_analysis['primary_genre']} - {vibe_analysis['mood']}")
        
        return {
            **state,
            "vibe_analysis": vibe_analysis
        }
        
    except Exception as e:
        logger.error(f"Vibe check failed: {e}")
        # Return default vibe if analysis fails
        return {
            **state,
            "vibe_analysis": {
                "primary_genre": "Fiction",
                "mood": "Neutral",
                "themes": [],
                "complexity": "moderate",
                "language_ratio": state.get("language_ratio", {"en": 1.0})
            },
            "errors": state.get("errors", []) + [str(e)]
        }


async def auto_cast_node(state: IngestionState) -> IngestionState:
    """
    Auto-Cast node: Select the best narrator character.
    
    Based on the vibe analysis, automatically selects
    one of the 12 premium characters.
    
    Args:
        state: Current ingestion state with vibe analysis
        
    Returns:
        Updated state with selected character
    """
    logger.info("Running auto-cast for narrator selection")
    
    try:
        vibe = state.get("vibe_analysis", {})
        primary_genre = vibe.get("primary_genre", "Fiction")
        language_ratio = vibe.get("language_ratio", {"en": 1.0})
        
        # Auto-select character
        cast_result = character_service.auto_cast(primary_genre, language_ratio)
        
        character = cast_result["character"]
        voice_engine = cast_result["voice_engine"]
        
        logger.info(f"Auto-cast selected: {character['name']} (engine: {voice_engine})")
        
        return {
            **state,
            "selected_character_id": character["id"],
            "voice_engine": voice_engine
        }
        
    except Exception as e:
        logger.error(f"Auto-cast failed: {e}")
        # Default to Raj the Storyteller
        return {
            **state,
            "selected_character_id": "raj",
            "voice_engine": "kokoro-tts",
            "errors": state.get("errors", []) + [str(e)]
        }
