"""
VibeScript Director - Prefetch Service
3-page lookahead buffer for zero-latency page transitions.
"""

import asyncio
import logging
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

from app.config import get_settings
from app.graph.state import GenerationStatus, PrefetchJob

logger = logging.getLogger(__name__)


@dataclass
class CachedPage:
    """Cached page generation result."""
    
    book_id: str
    page_num: int
    text: str
    narration: str
    image_path: str
    audio_path: str
    timestamps: dict[str, int]
    bgm_mood: str
    generation_time_ms: int
    
    def to_dict(self) -> dict:
        """Convert to API response dict."""
        return {
            "book_id": self.book_id,
            "page_num": self.page_num,
            "text": self.text,
            "narration": self.narration,
            "image_url": self.image_path,
            "audio_url": self.audio_path,
            "timestamps": self.timestamps,
            "bgm_mood": self.bgm_mood,
            "is_cached": True,
            "generation_time_ms": self.generation_time_ms
        }


class LRUCache:
    """Simple LRU cache for pages."""
    
    def __init__(self, capacity: int = 10) -> None:
        """Initialize cache with given capacity."""
        self.capacity = capacity
        self._cache: OrderedDict[str, CachedPage] = OrderedDict()
    
    def _make_key(self, book_id: str, page_num: int) -> str:
        """Create cache key from book_id and page_num."""
        return f"{book_id}:{page_num}"
    
    def get(self, book_id: str, page_num: int) -> Optional[CachedPage]:
        """Get cached page, returns None if not found."""
        key = self._make_key(book_id, page_num)
        if key in self._cache:
            # Move to end (most recently used)
            self._cache.move_to_end(key)
            return self._cache[key]
        return None
    
    def put(self, page: CachedPage) -> None:
        """Add page to cache, evicting oldest if at capacity."""
        key = self._make_key(page.book_id, page.page_num)
        
        if key in self._cache:
            self._cache.move_to_end(key)
            self._cache[key] = page
        else:
            if len(self._cache) >= self.capacity:
                # Remove oldest
                self._cache.popitem(last=False)
            self._cache[key] = page
    
    def has(self, book_id: str, page_num: int) -> bool:
        """Check if page is in cache."""
        return self._make_key(book_id, page_num) in self._cache
    
    def clear(self, book_id: Optional[str] = None) -> None:
        """Clear cache, optionally for specific book only."""
        if book_id is None:
            self._cache.clear()
        else:
            keys_to_remove = [
                k for k in self._cache.keys()
                if k.startswith(f"{book_id}:")
            ]
            for key in keys_to_remove:
                del self._cache[key]
    
    def size(self) -> int:
        """Get current cache size."""
        return len(self._cache)


class PrefetchService:
    """
    Manages background prefetching of upcoming pages.
    
    While user is reading page N, generates pages N+1, N+2, N+3
    in the background for instant delivery.
    """
    
    def __init__(self) -> None:
        """Initialize the prefetch service."""
        self.settings = get_settings()
        self.buffer_size = self.settings.prefetch_pages
        
        # Page cache
        self._cache = LRUCache(capacity=15)
        
        # Active prefetch jobs
        self._active_jobs: dict[str, asyncio.Task] = {}
        
        # Generation function (set by orchestrator)
        self._generate_fn: Optional[Callable] = None
        
        # Lock for thread-safe operations
        self._lock = asyncio.Lock()
        
        # Current book state
        self._current_book_id: Optional[str] = None
        self._current_page: int = 0
    
    def set_generator(self, generate_fn: Callable) -> None:
        """
        Set the page generation function.
        
        Args:
            generate_fn: Async function that generates a page
        """
        self._generate_fn = generate_fn
    
    async def get_page(
        self,
        book_id: str,
        page_num: int,
        force_regenerate: bool = False
    ) -> Optional[CachedPage]:
        """
        Get a page, from cache if available.
        
        Args:
            book_id: Book ID
            page_num: Page number
            force_regenerate: Force regeneration even if cached
            
        Returns:
            Cached page or None if generation needed
        """
        if not force_regenerate:
            cached = self._cache.get(book_id, page_num)
            if cached:
                logger.debug(f"Cache HIT for {book_id} page {page_num}")
                return cached
        
        logger.debug(f"Cache MISS for {book_id} page {page_num}")
        return None
    
    async def cache_page(self, page: CachedPage) -> None:
        """Add a generated page to cache."""
        async with self._lock:
            self._cache.put(page)
            logger.debug(f"Cached page {page.page_num} for book {page.book_id}")
    
    async def start_prefetch(
        self,
        book_id: str,
        current_page: int,
        total_pages: int
    ) -> None:
        """
        Start prefetching upcoming pages in background.
        
        Args:
            book_id: Book ID
            current_page: Current page being read
            total_pages: Total pages in book
        """
        if self._generate_fn is None:
            logger.warning("No generator function set, skipping prefetch")
            return
        
        async with self._lock:
            self._current_book_id = book_id
            self._current_page = current_page
        
        # Determine pages to prefetch
        pages_to_prefetch = []
        for i in range(1, self.buffer_size + 1):
            next_page = current_page + i
            if next_page <= total_pages:
                # Skip if already cached
                if not self._cache.has(book_id, next_page):
                    pages_to_prefetch.append(next_page)
        
        if not pages_to_prefetch:
            logger.debug("All upcoming pages already cached")
            return
        
        logger.info(f"Prefetching pages: {pages_to_prefetch}")
        
        # Cancel any existing prefetch jobs for this book that are no longer relevant
        await self._cancel_stale_jobs(book_id, pages_to_prefetch)
        
        # Start new prefetch jobs
        for i, page_num in enumerate(pages_to_prefetch):
            job_key = f"{book_id}:{page_num}"
            
            if job_key in self._active_jobs:
                continue  # Already being generated
            
            # Create background task with priority (lower index = higher priority)
            task = asyncio.create_task(
                self._prefetch_page(book_id, page_num, priority=i)
            )
            self._active_jobs[job_key] = task
    
    async def _cancel_stale_jobs(
        self,
        book_id: str,
        relevant_pages: list[int]
    ) -> None:
        """Cancel prefetch jobs for pages no longer needed."""
        relevant_keys = {f"{book_id}:{p}" for p in relevant_pages}
        
        stale_jobs = [
            key for key in self._active_jobs.keys()
            if key.startswith(f"{book_id}:") and key not in relevant_keys
        ]
        
        for key in stale_jobs:
            task = self._active_jobs.pop(key, None)
            if task and not task.done():
                task.cancel()
                logger.debug(f"Cancelled stale prefetch: {key}")
    
    async def _prefetch_page(
        self,
        book_id: str,
        page_num: int,
        priority: int
    ) -> None:
        """
        Background task to prefetch a single page.
        
        Args:
            book_id: Book ID
            page_num: Page to generate
            priority: Priority (0 = highest)
        """
        job_key = f"{book_id}:{page_num}"
        
        try:
            # Add small delay based on priority to prevent overwhelming resources
            await asyncio.sleep(priority * 0.5)
            
            # Check if still relevant
            async with self._lock:
                if (
                    self._current_book_id != book_id or
                    page_num <= self._current_page or
                    page_num > self._current_page + self.buffer_size
                ):
                    logger.debug(f"Prefetch no longer relevant: {job_key}")
                    return
            
            # Generate the page
            logger.debug(f"Prefetching page {page_num}")
            result = await self._generate_fn(book_id, page_num)
            
            if result:
                await self.cache_page(result)
                logger.info(f"Prefetched page {page_num} successfully")
            
        except asyncio.CancelledError:
            logger.debug(f"Prefetch cancelled: {job_key}")
        except Exception as e:
            logger.error(f"Prefetch failed for {job_key}: {e}")
        finally:
            # Remove from active jobs
            self._active_jobs.pop(job_key, None)
    
    async def clear_book_cache(self, book_id: str) -> None:
        """
        Clear cache for a specific book.
        
        Used when character is switched mid-book.
        """
        # Cancel all active jobs for this book
        jobs_to_cancel = [
            key for key in self._active_jobs.keys()
            if key.startswith(f"{book_id}:")
        ]
        
        for key in jobs_to_cancel:
            task = self._active_jobs.pop(key, None)
            if task and not task.done():
                task.cancel()
        
        # Clear cache
        self._cache.clear(book_id)
        logger.info(f"Cleared cache for book {book_id}")
    
    def get_cache_stats(self) -> dict:
        """Get cache statistics."""
        return {
            "cache_size": self._cache.size(),
            "cache_capacity": self._cache.capacity,
            "active_jobs": len(self._active_jobs),
            "current_book": self._current_book_id,
            "current_page": self._current_page
        }


# Global singleton instance
prefetch_service = PrefetchService()
