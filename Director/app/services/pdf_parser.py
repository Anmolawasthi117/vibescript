"""
VibeScript Director - PDF Parser Service
Smart PDF ingestion using PyMuPDF4LLM.
"""

import hashlib
import logging
import re
from pathlib import Path
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


# Patterns for detecting story start
STORY_START_PATTERNS = [
    r"^chapter\s*(one|1|i)\b",
    r"^prologue\b",
    r"^part\s*(one|1|i)\b",
    r"^once upon a time",
    r"^the\s+\w+\s+(was|were|had|is)\b",  # Narrative opening
    r"^[\"']",  # Starts with dialogue
    r"^it\s+was\s+a\b",
    r"^in\s+the\s+(year|beginning|time)",
]

# Patterns for noise pages to skip
NOISE_PATTERNS = [
    r"copyright\s*©",
    r"all rights reserved",
    r"isbn\s*[:\-]?\s*\d",
    r"^table of contents$",
    r"^contents$",
    r"^index$",
    r"^acknowledgments?$",
    r"^dedication$",
    r"^about the author$",
    r"^foreword$",
    r"^preface$",
    r"^introduction$",
    r"library of congress",
    r"printed in",
    r"first (edition|printing|published)",
]


class PDFParser:
    """
    Smart PDF parser with noise filtering and story detection.
    
    Uses PyMuPDF4LLM for markdown-optimized extraction.
    """
    
    def __init__(self) -> None:
        """Initialize the parser."""
        self.settings = get_settings()
        self._story_patterns = [
            re.compile(p, re.IGNORECASE | re.MULTILINE)
            for p in STORY_START_PATTERNS
        ]
        self._noise_patterns = [
            re.compile(p, re.IGNORECASE | re.MULTILINE)
            for p in NOISE_PATTERNS
        ]
    
    def compute_file_hash(self, file_path: Path) -> str:
        """Compute SHA-256 hash of file for deduplication."""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()
    
    def extract_pages(self, file_path: Path) -> list[str]:
        """
        Extract all pages as markdown text.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            List of page texts
        """
        try:
            import pymupdf4llm
        except ImportError:
            logger.error("pymupdf4llm not installed")
            raise
        
        logger.info(f"Extracting pages from: {file_path}")
        
        # Extract as markdown for better LLM readability
        pages = pymupdf4llm.to_markdown(
            str(file_path),
            page_chunks=True,  # Get each page separately
            write_images=False  # Don't extract images
        )
        
        # Extract text from each page chunk
        page_texts = []
        for page in pages:
            if isinstance(page, dict):
                text = page.get("text", "")
            else:
                text = str(page)
            page_texts.append(text.strip())
        
        logger.info(f"Extracted {len(page_texts)} pages")
        return page_texts
    
    def _is_noise_page(self, text: str) -> bool:
        """Check if a page is likely noise (copyright, index, etc.)."""
        text_lower = text.lower().strip()
        
        # Very short pages are often noise
        if len(text_lower) < 100:
            return True
        
        # Check for noise patterns
        for pattern in self._noise_patterns:
            if pattern.search(text_lower):
                # Check if it's the primary content
                lines = text_lower.split("\n")
                meaningful_lines = [l for l in lines if len(l.strip()) > 20]
                if len(meaningful_lines) < 3:
                    return True
        
        return False
    
    def _is_story_start(self, text: str) -> bool:
        """Check if page appears to be the start of the story."""
        text_stripped = text.strip()
        
        # Check for story start patterns
        for pattern in self._story_patterns:
            if pattern.search(text_stripped):
                return True
        
        # Check for narrative characteristics
        # - Has dialogue (quoted text)
        # - Has paragraph structure
        # - Has descriptive prose
        
        has_dialogue = bool(re.search(r'["\'][^"\']{10,}["\']', text_stripped))
        has_paragraphs = text_stripped.count("\n\n") >= 2
        has_prose = len(text_stripped) > 500
        
        if has_dialogue and has_paragraphs and has_prose:
            return True
        
        return False
    
    def detect_story_start(
        self,
        pages: list[str],
        scan_limit: int = 15
    ) -> tuple[int, list[int]]:
        """
        Detect where the actual story begins.
        
        Scans first N pages and identifies noise pages to skip.
        
        Args:
            pages: List of page texts
            scan_limit: Number of pages to scan
            
        Returns:
            Tuple of (story_start_page, noise_page_indices)
        """
        noise_pages = []
        story_start = 0
        
        scan_pages = pages[:min(scan_limit, len(pages))]
        
        for i, page_text in enumerate(scan_pages):
            if self._is_noise_page(page_text):
                noise_pages.append(i)
                continue
            
            if self._is_story_start(page_text):
                story_start = i
                break
        
        # If no clear story start found, use first non-noise page
        if story_start == 0 and noise_pages:
            for i in range(len(scan_pages)):
                if i not in noise_pages:
                    story_start = i
                    break
        
        logger.info(f"Story starts at page {story_start + 1}, {len(noise_pages)} noise pages")
        return story_start, noise_pages
    
    def extract_title(self, pages: list[str]) -> str:
        """
        Try to extract book title from first few pages.
        
        Args:
            pages: List of page texts
            
        Returns:
            Detected title or "Untitled"
        """
        # Look in first 5 pages
        for page in pages[:5]:
            lines = page.strip().split("\n")
            
            for line in lines:
                line = line.strip()
                
                # Skip empty or very long lines
                if not line or len(line) > 100:
                    continue
                
                # Skip noise indicators
                if any(p.search(line) for p in self._noise_patterns):
                    continue
                
                # Title is often a short, capitalized line
                if (
                    len(line) > 3 and
                    len(line) < 80 and
                    not line.startswith("By") and
                    not line.startswith("Copyright") and
                    not re.match(r"^\d+$", line)  # Not just a page number
                ):
                    # Check if it looks like a title
                    words = line.split()
                    if len(words) <= 10:
                        # Remove markdown formatting
                        title = re.sub(r"^#+\s*", "", line)
                        title = re.sub(r"\*+", "", title)
                        return title.strip()
        
        return "Untitled"
    
    async def parse_pdf(
        self,
        file_path: Path,
        save_copy: bool = True
    ) -> dict:
        """
        Full PDF parsing pipeline.
        
        Args:
            file_path: Path to PDF file
            save_copy: Whether to save a copy to data directory
            
        Returns:
            Dict with parsing results
        """
        # Compute hash for deduplication
        file_hash = self.compute_file_hash(file_path)
        
        # Extract all pages
        pages = self.extract_pages(file_path)
        
        # Detect story start
        story_start, noise_pages = self.detect_story_start(pages)
        
        # Extract title
        title = self.extract_title(pages)
        
        # Save copy if requested
        saved_path = file_path
        if save_copy:
            data_dir = Path("./data/pdfs").resolve()  # Use absolute path
            data_dir.mkdir(parents=True, exist_ok=True)
            saved_path = data_dir / f"{file_hash[:16]}.pdf"
            if not saved_path.exists():
                import shutil
                shutil.copy(file_path, saved_path)
        
        return {
            "file_path": str(saved_path.resolve()),  # Store absolute path
            "file_hash": file_hash,
            "title": title,
            "total_pages": len(pages),
            "story_start_page": story_start,
            "noise_pages": noise_pages,
            "pages": pages
        }


# Global singleton instance
pdf_parser = PDFParser()
