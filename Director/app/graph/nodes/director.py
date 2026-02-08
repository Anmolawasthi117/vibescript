"""
VibeScript Director - Director Graph Node
Script generation with tone tags and persona reactions.
"""

import logging
from typing import Any

from app.engines.llm import llm_engine
from app.graph.state import GenerationState, GenerationStatus
from app.services.character import character_service

logger = logging.getLogger(__name__)


async def director_node(state: GenerationState) -> GenerationState:
    """
    Director node: Generate narration script with tone tags.
    
    This is the brain of the page generation pipeline.
    It rewrites the raw text into an engaging narration script
    with emotional tone tags like [Sigh], [Shocked], etc.
    
    Args:
        state: Current generation state with raw text
        
    Returns:
        Updated state with narration script
    """
    logger.info(f"Director generating script for page {state.get('page_num')}")
    
    try:
        raw_text = state.get("raw_text", "")
        character_id = state.get("character_id", "raj")
        world_facts = state.get("world_facts", [])
        
        # Get character context
        char_context = character_service.get_character_context(character_id)
        if not char_context:
            logger.warning(f"Character {character_id} not found, using default")
            char_context = character_service.get_character_context("raj")
        
        # Generate the narration script
        narration = llm_engine.generate_script(
            text=raw_text,
            character_prompt=char_context.system_prompt,
            world_facts=world_facts
        )
        
        # Generate image prompt
        current_mood = state.get("current_mood", "neutral")
        visual_context = state.get("visual_context")
        world_facts = state.get("world_facts", [])
        
        image_prompt = llm_engine.generate_image_prompt(
            text=raw_text,
            mood=str(current_mood),
            visual_context=visual_context,
            story_context=world_facts
        )
        
        logger.info(f"Script generated: {len(narration)} chars")
        
        return {
            **state,
            "narration_script": narration,
            "image_prompt": image_prompt,
            "status": GenerationStatus.PROCESSING
        }
        
    except Exception as e:
        logger.error(f"Director node failed: {e}")
        return {
            **state,
            "narration_script": state.get("raw_text", ""),  # Fallback to raw text
            "status": GenerationStatus.FAILED,
            "errors": state.get("errors", []) + [str(e)]
        }
