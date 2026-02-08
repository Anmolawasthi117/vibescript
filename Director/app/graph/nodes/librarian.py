"""
VibeScript Director - Librarian Graph Node
Smart PDF ingestion with noise filtering.
"""

import logging
import time
from typing import Any

from app.engines.tts import detect_language_ratio
from app.graph.state import IngestionState
from app.services.pdf_parser import pdf_parser

logger = logging.getLogger(__name__)


async def librarian_node(state: IngestionState) -> IngestionState:
    """
    Librarian node: Parse PDF and detect story start.
    
    This is the first node in the ingestion graph.
    It reads the PDF, extracts all pages, and identifies
    where the actual story begins (skipping copyright, index, etc.)
    
    Args:
        state: Current ingestion state with file_path
        
    Returns:
        Updated state with parsed pages and story start
    """
    start_time = time.time()
    
    logger.info(f"Librarian processing: {state.get('file_path')}")
    
    try:
        from pathlib import Path
        
        file_path = Path(state["file_path"])
        
        # Parse the PDF
        result = await pdf_parser.parse_pdf(file_path)
        
        # Extract all page texts
        raw_pages = result["pages"]
        total_pages = result["total_pages"]
        
        # Get story start info
        story_start = result["story_start_page"]
        noise_pages = result["noise_pages"]
        
        # Get first 15 pages for fast-scan analysis
        scan_pages = raw_pages[:min(15, len(raw_pages))]
        
        # Detect language distribution from sample pages
        sample_text = " ".join(raw_pages[story_start:story_start + 5])
        language_ratio = detect_language_ratio(sample_text)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        return {
            **state,
            "raw_pages": raw_pages,
            "total_pages": total_pages,
            "scan_pages": scan_pages,
            "story_start_page": story_start,
            "noise_pages": noise_pages,
            "detected_title": result["title"],
            "file_hash": result["file_hash"],
            "language_ratio": language_ratio,
            "processing_time_ms": processing_time,
            "errors": []
        }
        
    except Exception as e:
        logger.error(f"Librarian node failed: {e}")
        return {
            **state,
            "errors": [str(e)]
        }
