"""
VibeScript Director - LangGraph Orchestrator
Stateful graph orchestration for ingestion and generation pipelines.
"""

import logging
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from langgraph.graph import END, StateGraph

from app.config import get_settings
from app.graph.nodes import (
    auto_cast_node,
    director_node,
    dispatcher_node,
    fetch_world_facts,
    librarian_node,
    memory_node,
    save_world_facts,
    vibe_check_node,
)
from app.graph.state import (
    GenerationState,
    GenerationStatus,
    IngestionState,
    MoodType,
)
from app.services.prefetch import CachedPage, prefetch_service

logger = logging.getLogger(__name__)
settings = get_settings()


class DirectorOrchestrator:
    """
    Main orchestrator for VibeScript Director.
    
    Manages two LangGraph pipelines:
    1. Ingestion Pipeline: PDF → Librarian → Vibe Check → Auto-Cast
    2. Generation Pipeline: Page → Director → Memory → Dispatcher
    """
    
    def __init__(self) -> None:
        """Initialize the orchestrator."""
        self._ingestion_graph = None
        self._generation_graph = None
        self._initialized = False
    
    def _build_ingestion_graph(self) -> StateGraph:
        """Build the ingestion pipeline graph."""
        graph = StateGraph(IngestionState)
        
        # Add nodes
        graph.add_node("librarian", librarian_node)
        graph.add_node("vibe_check", vibe_check_node)
        graph.add_node("auto_cast", auto_cast_node)
        
        # Define edges
        graph.set_entry_point("librarian")
        graph.add_edge("librarian", "vibe_check")
        graph.add_edge("vibe_check", "auto_cast")
        graph.add_edge("auto_cast", END)
        
        return graph.compile()
    
    def _build_generation_graph(self) -> StateGraph:
        """Build the generation pipeline graph."""
        graph = StateGraph(GenerationState)
        
        # Add nodes
        graph.add_node("director", director_node)
        graph.add_node("memory", memory_node)
        graph.add_node("dispatcher", dispatcher_node)
        
        # Define edges
        graph.set_entry_point("director")
        graph.add_edge("director", "memory")
        graph.add_edge("memory", "dispatcher")
        graph.add_edge("dispatcher", END)
        
        return graph.compile()
    
    def initialize(self) -> None:
        """Initialize the orchestrator and compile graphs."""
        if self._initialized:
            return
        
        logger.info("Initializing Director orchestrator...")
        
        # Build graphs
        self._ingestion_graph = self._build_ingestion_graph()
        self._generation_graph = self._build_generation_graph()
        
        # Set up prefetch service
        prefetch_service.set_generator(self._generate_page_for_prefetch)
        
        self._initialized = True
        logger.info("Orchestrator initialized successfully")
    
    async def ingest_pdf(self, file_path: Path) -> dict[str, Any]:
        """
        Run the ingestion pipeline on a PDF.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Ingestion result with book_id, vibe_report, etc.
        """
        self.initialize()
        
        start_time = time.time()
        book_id = str(uuid.uuid4())
        
        logger.info(f"Starting ingestion for: {file_path}")
        
        # Create initial state
        initial_state: IngestionState = {
            "file_path": str(file_path),
            "book_id": book_id,
        }
        
        # Run the ingestion graph
        result = await self._ingestion_graph.ainvoke(initial_state)
        
        # Save to database (handles duplicates)
        actual_book_id, is_new = await self._save_book_metadata(book_id, result)
        
        total_time = int((time.time() - start_time) * 1000)
        
        return {
            "book_id": actual_book_id,  # Use actual book_id (may be existing)
            "title": result.get("detected_title", "Untitled"),
            "total_pages": result.get("total_pages", 0),
            "start_page": result.get("story_start_page", 0) + 1,  # 1-indexed for API
            "vibe_report": result.get("vibe_analysis", {}),
            "suggested_cast": {
                "character_id": result.get("selected_character_id", "raj"),
                "voice_engine": result.get("voice_engine", "kokoro-tts")
            },
            "processing_time_ms": total_time,
            "errors": result.get("errors", []),
            "is_duplicate": not is_new
        }
    
    async def _save_book_metadata(
        self,
        book_id: str,
        result: IngestionState
    ) -> tuple[str, bool]:
        """
        Save ingested book metadata to database.
        
        Returns:
            Tuple of (book_id, is_new) where is_new is False if book already exists
        """
        from sqlalchemy import select
        from app.core.database import get_session
        from app.core.models import Book
        
        file_hash = result.get("file_hash", "")
        
        async with get_session() as session:
            # Check if book with same file_hash already exists
            existing = await session.execute(
                select(Book).where(Book.file_hash == file_hash)
            )
            existing_book = existing.scalar_one_or_none()
            
            if existing_book:
                # Update the existing book's file_path (might have moved)
                existing_book.file_path = result.get("file_path", existing_book.file_path)
                logger.info(f"Book already exists: {existing_book.id}")
                return existing_book.id, False
            
            # Create new book
            book = Book(
                id=book_id,
                title=result.get("detected_title", "Untitled"),
                file_hash=file_hash,
                file_path=result.get("file_path", ""),
                total_pages=result.get("total_pages", 0),
                start_page=result.get("story_start_page", 0),
                vibe_data=result.get("vibe_analysis"),
                character_id=result.get("selected_character_id")
            )
            session.add(book)
        
        logger.info(f"Saved book metadata: {book_id}")
        return book_id, True
    
    async def generate_page(
        self,
        book_id: str,
        page_num: int,
        force_regenerate: bool = False
    ) -> dict[str, Any]:
        """
        Generate content for a specific page.
        
        Args:
            book_id: Book ID
            page_num: Page number (1-indexed)
            force_regenerate: Force regeneration even if cached
            
        Returns:
            Generated page content
        """
        self.initialize()
        
        # Check cache first
        if not force_regenerate:
            cached = await prefetch_service.get_page(book_id, page_num)
            if cached:
                logger.info(f"Returning cached page {page_num}")
                return cached.to_dict()
        
        # Generate the page
        result = await self._run_generation_pipeline(book_id, page_num)
        
        # Cache the result
        if result and result.get("status") != "failed":
            cached_page = CachedPage(
                book_id=book_id,
                page_num=page_num,
                text=result.get("text", ""),
                narration=result.get("narration", ""),
                image_path=result.get("image_path", ""),
                audio_path=result.get("audio_path", ""),
                timestamps=result.get("timestamps", {}),
                bgm_mood=result.get("bgm_mood", "peaceful"),
                generation_time_ms=result.get("generation_time_ms", 0)
            )
            await prefetch_service.cache_page(cached_page)
        
        # Start prefetching upcoming pages
        book_data = await self._get_book_data(book_id)
        if book_data:
            await prefetch_service.start_prefetch(
                book_id=book_id,
                current_page=page_num,
                total_pages=book_data.get("total_pages", 0)
            )
        
        return result
    
    async def _run_generation_pipeline(
        self,
        book_id: str,
        page_num: int
    ) -> dict[str, Any]:
        """Run the generation pipeline for a single page."""
        start_time = time.time()
        
        logger.info(f"Generating page {page_num} for book {book_id}")
        
        # Fetch required data
        book_data = await self._get_book_data(book_id)
        if not book_data:
            return {"status": "failed", "error": "Book not found"}
        
        # Get page text
        raw_text = await self._get_page_text(book_id, page_num)
        if not raw_text:
            return {"status": "failed", "error": "Page not found"}
        
        # Fetch world facts
        world_facts = await fetch_world_facts(book_id, page_num - 1)
        
        vibe_data = book_data.get("vibe_data", {}) or {}
        visual_context = {
            "visual_style": vibe_data.get("visual_style"),
            "character_visuals": vibe_data.get("character_visuals")
        }
        
        # Create initial state
        initial_state: GenerationState = {
            "book_id": book_id,
            "page_num": page_num,
            "raw_text": raw_text,
            "character_id": book_data.get("character_id", "raj"),
            "world_facts": world_facts,
            "visual_context": visual_context,
            "current_mood": MoodType.PEACEFUL,
            "status": GenerationStatus.PROCESSING,
        }
        
        # Run the generation graph
        result = await self._generation_graph.ainvoke(initial_state)
        
        # Save extracted facts
        new_facts = result.get("new_facts", [])
        if new_facts:
            await save_world_facts(book_id, page_num, new_facts)
        
        total_time = int((time.time() - start_time) * 1000)
        
        return {
            "book_id": book_id,
            "page_num": page_num,
            "text": raw_text,
            "narration": result.get("narration_script", raw_text),
            "image_url": result.get("image_path", ""),
            "audio_url": result.get("audio_path", ""),
            "bgm_mood": str(result.get("current_mood", MoodType.PEACEFUL).value),
            "timestamps": result.get("word_timestamps", {}),
            "is_cached": False,
            "generation_time_ms": total_time,
            "status": result.get("status", GenerationStatus.COMPLETED).value
        }
    
    async def _generate_page_for_prefetch(
        self,
        book_id: str,
        page_num: int
    ) -> CachedPage | None:
        """Generate a page for the prefetch service."""
        result = await self._run_generation_pipeline(book_id, page_num)
        
        if result and result.get("status") != "failed":
            return CachedPage(
                book_id=book_id,
                page_num=page_num,
                text=result.get("text", ""),
                narration=result.get("narration", ""),
                image_path=result.get("image_url", ""),
                audio_path=result.get("audio_url", ""),
                timestamps=result.get("timestamps", {}),
                bgm_mood=result.get("bgm_mood", "peaceful"),
                generation_time_ms=result.get("generation_time_ms", 0)
            )
        return None
    
    async def _get_book_data(self, book_id: str) -> dict | None:
        """Get book metadata from database."""
        from sqlalchemy import select
        from app.core.database import get_session
        from app.core.models import Book
        
        async with get_session() as session:
            result = await session.execute(
                select(Book).where(Book.id == book_id)
            )
            book = result.scalar_one_or_none()
            
            if book:
                return {
                    "id": book.id,
                    "title": book.title,
                    "total_pages": book.total_pages,
                    "start_page": book.start_page,
                    "character_id": book.character_id,
                    "vibe_data": book.vibe_data
                }
        return None
    
    async def _get_page_text(self, book_id: str, page_num: int) -> str | None:
        """Get raw page text from database or PDF."""
        from sqlalchemy import select
        from app.core.database import get_session
        from app.core.models import Book, Page
        
        # First check if we have it in the pages table
        async with get_session() as session:
            result = await session.execute(
                select(Page)
                .where(Page.book_id == book_id)
                .where(Page.page_num == page_num)
            )
            page = result.scalar_one_or_none()
            
            if page:
                return page.raw_text
            
            # Otherwise, extract from PDF
            book_result = await session.execute(
                select(Book).where(Book.id == book_id)
            )
            book = book_result.scalar_one_or_none()
            
            if not book:
                return None
            
            # Re-extract pages from PDF
            from app.services.pdf_parser import pdf_parser
            pdf_path = Path(book.file_path)
            
            # Try multiple path resolutions
            if not pdf_path.exists():
                # Try as relative to project root
                pdf_path = settings.cache_dir.parent / book.file_path
                
            if not pdf_path.exists():
                # Try in data/pdfs directory using file hash
                if hasattr(book, 'file_hash') and book.file_hash:
                    pdf_path = Path("./data/pdfs") / f"{book.file_hash[:16]}.pdf"
                
            if not pdf_path.exists():
                # Try just the filename in data/pdfs
                original_name = Path(book.file_path).name
                pdf_path = Path("./data/pdfs") / original_name
                    
            if not pdf_path.exists():
                logger.error(f"PDF not found for book {book_id}: tried {book.file_path}")
                return None
            
            pages = pdf_parser.extract_pages(pdf_path)
            
            # Adjust for 1-indexed page number
            idx = page_num - 1
            if 0 <= idx < len(pages):
                raw_text = pages[idx]
                
                # Save to database for future use
                new_page = Page(
                    book_id=book_id,
                    page_num=page_num,
                    raw_text=raw_text
                )
                session.add(new_page)
                
                return raw_text
        
        return None
    
    async def switch_character(
        self,
        book_id: str,
        character_id: str
    ) -> dict[str, Any]:
        """
        Switch the narrator character for a book.
        
        Args:
            book_id: Book ID
            character_id: New character ID
            
        Returns:
            Switch result
        """
        from sqlalchemy import update
        from app.core.database import get_session
        from app.core.models import Book
        from app.services.character import character_service
        
        # Validate character exists
        char = character_service.get_character(character_id)
        if not char:
            return {
                "success": False,
                "error": f"Character {character_id} not found"
            }
        
        # Update book
        async with get_session() as session:
            await session.execute(
                update(Book)
                .where(Book.id == book_id)
                .values(character_id=character_id)
            )
        
        # Clear prefetch cache for this book
        await prefetch_service.clear_book_cache(book_id)
        
        # Determine voice engine
        voice_engine = "kokoro-tts"
        if char.get("language_pref", "en") != "en":
            voice_engine = "edge-tts"
        
        logger.info(f"Switched character to {character_id} for book {book_id}")
        
        return {
            "success": True,
            "book_id": book_id,
            "new_character": {
                "character_id": character_id,
                "name": char.get("name"),
                "voice_engine": voice_engine
            },
            "message": f"Character switched to {char.get('name')}"
        }


# Global singleton instance
orchestrator = DirectorOrchestrator()
