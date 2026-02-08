"""
VibeScript Director - Memory Graph Node
Narrative fact extraction for consistency.
"""

import logging
from typing import Any

from app.engines.llm import llm_engine
from app.graph.state import GenerationState

logger = logging.getLogger(__name__)


async def memory_node(state: GenerationState) -> GenerationState:
    """
    Memory node: Extract key facts from the page.
    
    Maintains narrative memory by extracting:
    - Character information
    - Locations
    - Events
    - Important objects
    - Relationships
    
    These facts are used for:
    1. Keeping visuals consistent
    2. Enabling reactive narrator commentary
    3. Building world context
    
    Args:
        state: Current generation state
        
    Returns:
        Updated state with new facts
    """
    logger.info(f"Extracting facts from page {state.get('page_num')}")
    
    try:
        raw_text = state.get("raw_text", "")
        existing_facts = state.get("world_facts", [])
        
        # Extract new facts using LLM
        new_facts = llm_engine.extract_facts(
            text=raw_text,
            existing_facts=existing_facts
        )
        
        # Add page number to each fact
        page_num = state.get("page_num", 0)
        for fact in new_facts:
            fact["page_num"] = page_num
        
        # Merge with existing facts
        updated_facts = existing_facts + new_facts
        
        # Keep only last 50 facts to prevent context overflow
        if len(updated_facts) > 50:
            # Keep high-importance facts and recent ones
            sorted_facts = sorted(
                updated_facts,
                key=lambda f: (
                    -f.get("importance", 5),
                    -f.get("page_num", 0)
                )
            )
            updated_facts = sorted_facts[:50]
        
        logger.info(f"Extracted {len(new_facts)} new facts, total: {len(updated_facts)}")
        
        return {
            **state,
            "new_facts": new_facts,
            "world_facts": updated_facts
        }
        
    except Exception as e:
        logger.error(f"Memory node failed: {e}")
        return {
            **state,
            "new_facts": [],
            "errors": state.get("errors", []) + [str(e)]
        }


async def fetch_world_facts(
    book_id: str,
    up_to_page: int
) -> list[dict]:
    """
    Fetch world facts from database for a book.
    
    Args:
        book_id: Book ID
        up_to_page: Get facts up to this page number
        
    Returns:
        List of fact dicts
    """
    from sqlalchemy import select
    from app.core.database import get_session
    from app.core.models import WorldFact
    
    async with get_session() as session:
        result = await session.execute(
            select(WorldFact)
            .where(WorldFact.book_id == book_id)
            .where(WorldFact.page_num <= up_to_page)
            .order_by(WorldFact.page_num.desc())
            .limit(30)
        )
        
        facts = result.scalars().all()
        
        return [
            {
                "type": f.fact_type,
                "content": f.content,
                "importance": f.importance,
                "page_num": f.page_num
            }
            for f in facts
        ]


async def save_world_facts(
    book_id: str,
    page_num: int,
    facts: list[dict]
) -> None:
    """
    Save extracted facts to database.
    
    Args:
        book_id: Book ID
        page_num: Source page number
        facts: List of fact dicts
    """
    from app.core.database import get_session
    from app.core.models import WorldFact
    
    async with get_session() as session:
        for fact in facts:
            world_fact = WorldFact(
                book_id=book_id,
                page_num=page_num,
                fact_type=fact.get("type", "event"),
                content=fact.get("content", ""),
                importance=fact.get("importance", 5)
            )
            session.add(world_fact)
        
        logger.debug(f"Saved {len(facts)} facts for page {page_num}")
