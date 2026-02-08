"""
VibeScript Director - Cache Utilities
File caching and management utilities.
"""

import logging
import os
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def get_cache_path(book_id: str, page_num: int, asset_type: str) -> Path:
    """
    Get the cache path for a generated asset.
    
    Args:
        book_id: Book ID
        page_num: Page number
        asset_type: "image" or "audio"
        
    Returns:
        Path to the cached file
    """
    if asset_type == "image":
        return settings.cache_dir / "images" / f"{book_id}_p{page_num}.webp"
    elif asset_type == "audio":
        return settings.cache_dir / "audio" / f"{book_id}_p{page_num}.mp3"
    else:
        raise ValueError(f"Unknown asset type: {asset_type}")


def is_cached(book_id: str, page_num: int, asset_type: str) -> bool:
    """Check if an asset is cached."""
    path = get_cache_path(book_id, page_num, asset_type)
    return path.exists()


def get_cache_url(book_id: str, page_num: int, asset_type: str) -> str:
    """Get the URL path for a cached asset."""
    if asset_type == "image":
        return f"/cache/images/{book_id}_p{page_num}.webp"
    elif asset_type == "audio":
        return f"/cache/audio/{book_id}_p{page_num}.mp3"
    else:
        raise ValueError(f"Unknown asset type: {asset_type}")


def get_cache_size() -> dict:
    """Get cache size statistics."""
    image_dir = settings.cache_dir / "images"
    audio_dir = settings.cache_dir / "audio"
    
    def dir_size(path: Path) -> int:
        if not path.exists():
            return 0
        return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    
    def file_count(path: Path) -> int:
        if not path.exists():
            return 0
        return len(list(path.rglob("*")))
    
    image_size = dir_size(image_dir)
    audio_size = dir_size(audio_dir)
    
    return {
        "images": {
            "size_bytes": image_size,
            "size_mb": round(image_size / 1024 / 1024, 2),
            "count": file_count(image_dir)
        },
        "audio": {
            "size_bytes": audio_size,
            "size_mb": round(audio_size / 1024 / 1024, 2),
            "count": file_count(audio_dir)
        },
        "total_mb": round((image_size + audio_size) / 1024 / 1024, 2)
    }


def clear_cache(
    book_id: Optional[str] = None,
    older_than_days: Optional[int] = None
) -> dict:
    """
    Clear cache files.
    
    Args:
        book_id: Clear only files for this book (optional)
        older_than_days: Clear files older than N days (optional)
        
    Returns:
        Stats about cleared files
    """
    cleared = {"images": 0, "audio": 0}
    
    cutoff = None
    if older_than_days:
        cutoff = datetime.now() - timedelta(days=older_than_days)
    
    for subdir in ["images", "audio"]:
        cache_dir = settings.cache_dir / subdir
        if not cache_dir.exists():
            continue
        
        for file in cache_dir.iterdir():
            if not file.is_file():
                continue
            
            # Filter by book_id
            if book_id and not file.name.startswith(f"{book_id}_"):
                continue
            
            # Filter by age
            if cutoff:
                mtime = datetime.fromtimestamp(file.stat().st_mtime)
                if mtime > cutoff:
                    continue
            
            try:
                os.remove(file)
                cleared[subdir] += 1
            except Exception as e:
                logger.warning(f"Failed to delete {file}: {e}")
    
    logger.info(f"Cleared cache: {cleared}")
    return cleared


def clear_book_cache(book_id: str) -> dict:
    """Clear all cached files for a specific book."""
    return clear_cache(book_id=book_id)
