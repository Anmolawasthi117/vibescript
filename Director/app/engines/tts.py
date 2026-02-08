"""
VibeScript Director - TTS Engine
Production-ready TTS with Kokoro-TTS (English) and edge-tts (multilingual fallback).
"""

import io
import logging
import re
import asyncio
from pathlib import Path
from typing import Optional, AsyncGenerator
import soundfile as sf
import numpy as np

from app.config import get_settings
from app.engines.model_manager import ModelType, model_manager

logger = logging.getLogger(__name__)


# Regex patterns for language detection
INDIC_PATTERN = re.compile(
    r'[\u0900-\u097F'  # Devanagari (Hindi, Marathi, Sanskrit)
    r'\u0A00-\u0A7F'   # Gurmukhi (Punjabi)
    r'\u0A80-\u0AFF'   # Gujarati
    r'\u0B00-\u0B7F'   # Oriya
    r'\u0B80-\u0BFF'   # Tamil
    r'\u0C00-\u0C7F'   # Telugu
    r'\u0C80-\u0CFF'   # Kannada
    r'\u0D00-\u0D7F'   # Malayalam
    r'\u0D80-\u0DFF]'  # Sinhala
)

# Kokoro voice mapping
KOKORO_VOICES = {
    "male_warm": "am_adam",
    "female_warm": "af_heart",
    "male_neutral": "am_michael",
    "female_neutral": "af_bella",
    "british_male": "bm_george",
    "british_female": "bf_emma",
}

# Map edge-tts voice IDs to Kokoro voice IDs
EDGE_TO_KOKORO_MAP = {
    # Male voices
    "en-US-GuyNeural": "am_adam",      # Generic Male
    "en-US-DavisNeural": "am_michael", # Deep/Warrior
    "en-US-ChristopherNeural": "am_adam", # Comedic/Expressive
    "en-US-JasonNeural": "am_michael", # Youthful
    "en-US-SteffanNeural": "am_adam",  # Sci-Fi/Tech
    "en-GB-RyanNeural": "bm_george",   # British/Classic
    
    # Female voices
    "en-US-JennyNeural": "af_heart",   # Generic Female/Warm
    "en-US-AriaNeural": "af_bella",    # Educational/Clear
    "en-US-EmmaNeural": "bf_emma",     # Mystic/British
    "en-US-MichelleNeural": "af_nicole", # Horror/Whispery
}

# Edge-TTS voice mapping for multilingual support
EDGE_TTS_VOICES = {
    "en": "en-US-GuyNeural",
    "en_female": "en-US-JennyNeural",
    "hi": "hi-IN-MadhurNeural",
    "hi_female": "hi-IN-SwaraNeural",
    "pa": "pa-IN-GurpreetNeural",
    "ta": "ta-IN-ValluvarNeural",
    "te": "te-IN-ShrutiNeural",
    "bn": "bn-IN-TanishaaNeural",
    "mr": "mr-IN-AarohiNeural",
    "gu": "gu-IN-DhwaniNeural",
}


def detect_language_ratio(text: str) -> dict[str, float]:
    """
    Detect language distribution in text.
    
    Returns:
        Dict with language ratios, e.g., {"en": 0.85, "hi": 0.15}
    """
    total_chars = len(text.replace(" ", "").replace("\n", ""))
    if total_chars == 0:
        return {"en": 1.0}
    
    indic_chars = len(INDIC_PATTERN.findall(text))
    indic_ratio = indic_chars / total_chars
    
    if indic_ratio > 0.01:
        return {"en": 1 - indic_ratio, "indic": indic_ratio}
    
    return {"en": 1.0}


def should_use_indic_tts(text: str, threshold: float = 0.2) -> bool:
    """Check if text should use Indic TTS based on language ratio."""
    ratio = detect_language_ratio(text)
    indic_ratio = ratio.get("indic", 0)
    return indic_ratio >= threshold


class TTSEngine:
    """
    Production-ready Text-to-Speech engine.
    
    Uses:
    - Kokoro-TTS: High-quality English TTS (82M params, fast, local)
    - edge-tts: Fallback for Hindi, Punjabi, and other languages (cloud-based)
    
    Both run on CPU for parallel processing with other tasks.
    """
    
    def __init__(self) -> None:
        """Initialize the TTS engine."""
        self.settings = get_settings()
        self._kokoro_pipeline = None
        self._kokoro_loaded = False
        self._sample_rate = 24000  # Kokoro outputs at 24kHz
    
    def load_kokoro(self) -> bool:
        """
        Load Kokoro-TTS pipeline for English.
        
        Returns:
            True if loaded successfully, False otherwise
        """
        if self._kokoro_loaded and self._kokoro_pipeline is not None:
            return True
        
        if model_manager.is_loaded(ModelType.TTS_GLOBAL):
            self._kokoro_pipeline = model_manager.get_model(ModelType.TTS_GLOBAL)
            self._kokoro_loaded = True
            return True
        
        logger.info("Loading Kokoro-TTS pipeline...")
        
        try:
            from kokoro import KPipeline
            
            # Initialize pipeline for American English
            self._kokoro_pipeline = KPipeline(lang_code='a')
            
            model_manager.register_model(
                model_type=ModelType.TTS_GLOBAL,
                model=self._kokoro_pipeline,
                device="cpu",
                memory_mb=500  # Kokoro is lightweight
            )
            
            self._kokoro_loaded = True
            logger.info("Kokoro-TTS loaded successfully")
            return True
            
        except ImportError as e:
            logger.error(f"Kokoro not installed: {e}")
            logger.info("Install with: pip install kokoro soundfile")
            return False
        except Exception as e:
            logger.error(f"Failed to load Kokoro-TTS: {e}")
            return False
    
    def unload(self) -> None:
        """Unload TTS models to free memory."""
        model_manager.unload_model(ModelType.TTS_GLOBAL)
        self._kokoro_pipeline = None
        self._kokoro_loaded = False
        logger.info("TTS engine unloaded")
    
    def _synthesize_with_kokoro(
        self,
        text: str,
        voice: str = "af_heart"
    ) -> tuple[bytes, dict[str, int]]:
        """
        Synthesize speech using Kokoro-TTS.
        
        Args:
            text: Text to synthesize
            voice: Kokoro voice ID
            
        Returns:
            Tuple of (wav_bytes, word_timestamps)
        """
        if not self._kokoro_loaded:
            if not self.load_kokoro():
                raise RuntimeError("Kokoro-TTS not available")
        
        logger.debug(f"Synthesizing with Kokoro (voice: {voice}): {text[:50]}...")
        
        # Generate audio with Kokoro
        audio_segments = []
        word_timestamps = {}
        current_offset_ms = 0
        
        try:
            generator = self._kokoro_pipeline(text, voice=voice)
            
            for i, (graphemes, phonemes, audio) in enumerate(generator):
                audio_segments.append(audio)
                
                # Estimate word timestamps based on audio duration
                if audio is not None and len(audio) > 0:
                    segment_duration_ms = int(len(audio) / self._sample_rate * 1000)
                    
                    # Map words in this segment
                    words = graphemes.split() if graphemes else []
                    if words:
                        ms_per_word = segment_duration_ms / len(words)
                        for j, word in enumerate(words):
                            clean_word = re.sub(r'[^\w\s]', '', word)
                            if clean_word:
                                word_timestamps[clean_word] = int(current_offset_ms + j * ms_per_word)
                    
                    current_offset_ms += segment_duration_ms
            
            # Concatenate all audio segments
            if audio_segments:
                full_audio = np.concatenate(audio_segments)
                
                # Convert to WAV bytes
                buffer = io.BytesIO()
                sf.write(buffer, full_audio, self._sample_rate, format='WAV')
                wav_bytes = buffer.getvalue()
                
                return wav_bytes, word_timestamps
            
            raise RuntimeError("No audio generated by Kokoro")
            
        except Exception as e:
            logger.error(f"Kokoro synthesis failed: {e}")
            raise
    
    async def synthesize_with_edge_tts(
        self,
        text: str,
        voice: str = "en-US-GuyNeural"
    ) -> tuple[bytes, dict[str, int]]:
        """
        Synthesize speech using edge-tts (Microsoft).
        
        Args:
            text: Text to synthesize
            voice: Edge-TTS voice name
            
        Returns:
            Tuple of (audio_bytes, word_timestamps)
        """
        try:
            import edge_tts
        except ImportError:
            logger.error("edge-tts not installed. Install with: pip install edge-tts")
            raise
        
        logger.debug(f"Synthesizing with edge-tts (voice: {voice}): {text[:50]}...")
        
        communicate = edge_tts.Communicate(text, voice)
        
        audio_chunks = []
        word_timestamps = {}
        
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_chunks.append(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                word = chunk.get("text", "")
                offset_ms = chunk.get("offset", 0) // 10000  # Convert to ms
                if word:
                    word_timestamps[word] = offset_ms
        
        audio_data = b"".join(audio_chunks)
        return audio_data, word_timestamps
    
    def _generate_word_timestamps(
        self,
        text: str,
        audio_duration_ms: int
    ) -> dict[str, int]:
        """
        Generate approximate word timestamps based on text length.
        
        Args:
            text: Original text
            audio_duration_ms: Total audio duration in milliseconds
            
        Returns:
            Dict mapping words to start times
        """
        words = text.split()
        if not words:
            return {}
        
        ms_per_word = audio_duration_ms / len(words)
        
        timestamps = {}
        for i, word in enumerate(words):
            clean_word = re.sub(r'[^\w\s]', '', word)
            if clean_word:
                timestamps[clean_word] = int(i * ms_per_word)
        
        return timestamps
    
    async def synthesize(
        self,
        text: str,
        voice_config: Optional[dict] = None,
        save_path: Optional[Path] = None
    ) -> tuple[bytes, dict[str, int]]:
        """
        Synthesize speech from text.
        
        Automatically selects the appropriate TTS engine:
        - Kokoro-TTS for English content
        - edge-tts for Hindi/regional languages
        
        Args:
            text: Text to synthesize
            voice_config: Voice configuration dict with 'voice_id', 'language'
            save_path: Optional path to save audio
            
        Returns:
            Tuple of (audio_bytes, word_timestamps)
        """
        # Remove tone tags for TTS
        tone_tags = re.findall(r'\[(\w+)\]', text)
        clean_text = re.sub(r'\[\w+\]', '', text).strip()
        
        if not clean_text:
            raise ValueError("No text to synthesize after removing tone tags")
        
        # Detect if we should use Hindi/regional TTS
        use_indic = should_use_indic_tts(clean_text)
        
        # Determine voice
        if voice_config:
            voice_id = voice_config.get("voice_id")
            language = voice_config.get("language", "en")
        else:
            voice_id = None
            language = "hi" if use_indic else "en"
        
        logger.debug(f"TTS: language={language}, use_indic={use_indic}")
        
        # Select engine and synthesize
        if use_indic or language not in ["en", "english"]:
            # Use edge-tts for non-English
            voice = voice_id or EDGE_TTS_VOICES.get(language, EDGE_TTS_VOICES["en"])
            audio_data, timestamps = await self.synthesize_with_edge_tts(clean_text, voice)
        else:
            # Use Kokoro-TTS for English
            kokoro_voice = None
            
            # Check for explicit Kokoro ID (Preferred)
            if voice_config and voice_config.get("kokoro_voice_id"):
                kokoro_voice = voice_config.get("kokoro_voice_id")
            elif voice_id and voice_id in EDGE_TO_KOKORO_MAP:
                # Fallback to mapping
                kokoro_voice = EDGE_TO_KOKORO_MAP[voice_id]
            elif voice_id and voice_id in KOKORO_VOICES.values():
                kokoro_voice = voice_id  # Already a Kokoro voice
            else:
                kokoro_voice = KOKORO_VOICES.get("female_warm", "af_heart")
            
            logger.info(f"Using Kokoro voice: {kokoro_voice} (Original ID: {voice_id})")
            
            try:
                # Run Kokoro in thread pool to avoid blocking
                loop = asyncio.get_event_loop()
                audio_data, timestamps = await loop.run_in_executor(
                    None,
                    self._synthesize_with_kokoro,
                    clean_text,
                    kokoro_voice
                )
            except Exception as e:
                logger.warning(f"Kokoro failed, falling back to edge-tts: {e}")
                voice = EDGE_TTS_VOICES["en"]
                audio_data, timestamps = await self.synthesize_with_edge_tts(clean_text, voice)
        
        # Save if path provided
        if save_path:
            save_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Determine extension
            ext = save_path.suffix.lower()
            if ext not in [".wav", ".mp3"]:
                save_path = save_path.with_suffix(".wav")
            
            with open(save_path, "wb") as f:
                f.write(audio_data)
            
            logger.info(f"Audio saved to: {save_path}")
        
        return audio_data, timestamps
    
    async def synthesize_streaming(
        self,
        text: str,
        voice_config: Optional[dict] = None
    ) -> AsyncGenerator[dict, None]:
        """
        Generator for streaming TTS synthesis.
        
        Yields chunks of audio with word timing for real-time playback.
        
        Args:
            text: Text to synthesize
            voice_config: Voice configuration
            
        Yields:
            Dict with audio_chunk and words
        """
        try:
            import edge_tts
        except ImportError:
            raise ImportError("edge-tts required for streaming")
        
        clean_text = re.sub(r'\[\w+\]', '', text).strip()
        use_indic = should_use_indic_tts(clean_text)
        
        # Always use edge-tts for streaming (reliable chunked output)
        voice = EDGE_TTS_VOICES["hi"] if use_indic else EDGE_TTS_VOICES["en"]
        if voice_config:
            voice = voice_config.get("voice_id", voice)
        
        communicate = edge_tts.Communicate(clean_text, voice)
        
        chunk_index = 0
        current_words = []
        audio_buffer = b""
        CHUNK_SIZE = 8000  # Bytes per chunk
        
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_buffer += chunk["data"]
                
                # Yield when buffer is large enough
                while len(audio_buffer) >= CHUNK_SIZE:
                    yield {
                        "chunk_index": chunk_index,
                        "audio_bytes": audio_buffer[:CHUNK_SIZE],
                        "words": current_words,
                        "is_final": False
                    }
                    audio_buffer = audio_buffer[CHUNK_SIZE:]
                    current_words = []
                    chunk_index += 1
                    
            elif chunk["type"] == "WordBoundary":
                word = chunk.get("text", "")
                offset_ms = chunk.get("offset", 0) // 10000
                if word:
                    current_words.append({
                        "word": word,
                        "start_ms": offset_ms,
                        "end_ms": offset_ms + 100
                    })
        
        # Yield remaining audio
        if audio_buffer:
            yield {
                "chunk_index": chunk_index,
                "audio_bytes": audio_buffer,
                "words": current_words,
                "is_final": True
            }


# Global singleton instance
tts_engine = TTSEngine()
