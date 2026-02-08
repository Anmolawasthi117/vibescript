"""
VibeScript Director - BGM Engine
Background music generation using MusicGen from audiocraft.
"""

import logging
import asyncio
from pathlib import Path
from typing import Optional
import numpy as np

from app.config import get_settings
from app.engines.model_manager import ModelType, model_manager
from app.graph.state import MoodType

logger = logging.getLogger(__name__)


# Pre-defined prompts for each mood (optimized for MusicGen)
MOOD_PROMPTS = {
    MoodType.PEACEFUL: "calm ambient music, soft piano, gentle strings, relaxing atmosphere, meditation, peaceful",
    MoodType.TENSION: "tense orchestral music, suspenseful, dark strings, building tension, thriller, ominous",
    MoodType.ACTION: "epic action music, intense drums, fast tempo, heroic brass, cinematic battle",
    MoodType.ROMANTIC: "romantic piano music, gentle melody, warm strings, love theme, emotional",
    MoodType.MYSTERIOUS: "mysterious ambient music, eerie atmosphere, subtle tension, enigmatic, dark",
    MoodType.MELANCHOLY: "melancholic piano, sad strings, emotional, reflective, bittersweet melody",
    MoodType.TRIUMPHANT: "triumphant orchestral music, victorious, uplifting brass, celebration, epic",
    MoodType.COMEDIC: "playful music, light-hearted, comedic, whimsical, fun melody, cheerful"
}


class BGMEngine:
    """
    Background music generation engine using MusicGen.
    
    Generates 10-second ambient loops for each mood type.
    Runs on CPU to allow parallel processing with other tasks.
    
    Features:
    - Pre-caches BGM for all moods on startup
    - Mood detection from text
    - Seamless loop generation
    """
    
    def __init__(self) -> None:
        """Initialize the BGM engine."""
        self.settings = get_settings()
        self._model = None
        self._loaded = False
        self._sample_rate = 32000  # MusicGen default
        
        # Cache for generated BGM loops
        self._cache: dict[MoodType, Path] = {}
        self._cache_dir = self.settings.cache_dir / "audio" / "bgm"
    
    def load(self) -> bool:
        """
        Load the MusicGen model.
        
        Returns:
            True if loaded successfully, False otherwise
        """
        if self._loaded and self._model is not None:
            return True
        
        if model_manager.is_loaded(ModelType.BGM):
            self._model = model_manager.get_model(ModelType.BGM)
            self._loaded = True
            return True
        
        logger.info("Loading MusicGen model (facebook/musicgen-small)...")
        
        try:
            from audiocraft.models import MusicGen
            
            # Load the small model for fast generation
            self._model = MusicGen.get_pretrained('facebook/musicgen-small')
            
            # Set generation parameters
            self._model.set_generation_params(
                duration=10,  # 10 seconds per generation
                use_sampling=True,
                top_k=250,
                temperature=1.0
            )
            
            # Get sample rate from model
            self._sample_rate = self._model.sample_rate
            
            model_manager.register_model(
                model_type=ModelType.BGM,
                model=self._model,
                device="cpu",
                memory_mb=1000  # Approximate
            )
            
            self._loaded = True
            logger.info(f"MusicGen loaded successfully (sample_rate: {self._sample_rate})")
            return True
            
        except ImportError as e:
            logger.error(f"audiocraft not installed: {e}")
            logger.info("Install with: pip install audiocraft")
            return False
        except Exception as e:
            logger.error(f"Failed to load MusicGen: {e}")
            return False
    
    def unload(self) -> None:
        """Unload the BGM model to free memory."""
        model_manager.unload_model(ModelType.BGM)
        self._model = None
        self._loaded = False
        logger.info("BGM engine unloaded")
    
    def _ensure_loaded(self) -> bool:
        """Ensure model is loaded before generation."""
        if not self._loaded or self._model is None:
            return self.load()
        return True
    
    def detect_mood_shift(
        self,
        current_mood: MoodType,
        text: str,
        previous_mood: Optional[MoodType] = None
    ) -> tuple[MoodType, bool]:
        """
        Detect if there's a mood shift in the text.
        
        Args:
            current_mood: Current background mood
            text: New page text
            previous_mood: Previous mood if any
            
        Returns:
            Tuple of (detected_mood, shift_detected)
        """
        # Mood detection keywords
        mood_keywords = {
            MoodType.PEACEFUL: ["calm", "quiet", "serene", "peaceful", "gentle", "soft", "tranquil"],
            MoodType.TENSION: ["tension", "fear", "danger", "worried", "suspicious", "dark", "anxious"],
            MoodType.ACTION: ["fight", "run", "chase", "battle", "attack", "explosion", "escape"],
            MoodType.ROMANTIC: ["love", "kiss", "heart", "embrace", "romantic", "passion", "tender"],
            MoodType.MYSTERIOUS: ["mystery", "secret", "hidden", "strange", "unknown", "shadow", "curious"],
            MoodType.MELANCHOLY: ["sad", "tears", "grief", "loss", "sorrow", "lonely", "regret"],
            MoodType.TRIUMPHANT: ["victory", "success", "triumph", "won", "celebrate", "hero", "achieved"],
            MoodType.COMEDIC: ["laugh", "funny", "joke", "smiled", "humorous", "comedy", "amusing"]
        }
        
        text_lower = text.lower()
        
        # Count keyword matches for each mood
        mood_scores: dict[MoodType, int] = {}
        for mood, keywords in mood_keywords.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                mood_scores[mood] = score
        
        # No strong signals, keep current mood
        if not mood_scores:
            return current_mood, False
        
        # Find highest scoring mood
        detected_mood = max(mood_scores, key=lambda m: mood_scores[m])
        
        # Check if significant shift (needs 2+ keyword matches)
        shift_detected = detected_mood != current_mood and mood_scores[detected_mood] >= 2
        
        return detected_mood, shift_detected
    
    def _generate_sync(
        self,
        mood: MoodType,
        duration_seconds: float = 10.0
    ) -> Optional[np.ndarray]:
        """
        Synchronous audio generation with MusicGen.
        
        Args:
            mood: Mood type to generate for
            duration_seconds: Duration of audio
            
        Returns:
            Numpy array of audio data or None if failed
        """
        if not self._ensure_loaded():
            logger.error("MusicGen not available")
            return None
        
        import torch
        
        prompt = MOOD_PROMPTS.get(mood, MOOD_PROMPTS[MoodType.PEACEFUL])
        
        logger.info(f"Generating BGM for mood: {mood.value}")
        logger.debug(f"Prompt: {prompt}")
        
        try:
            # Update duration if different
            if duration_seconds != 10.0:
                self._model.set_generation_params(duration=duration_seconds)
            
            # Generate audio
            with torch.no_grad():
                wav = self._model.generate([prompt])
            
            # wav shape: [batch, channels, samples]
            audio_array = wav[0, 0].cpu().numpy()
            
            return audio_array
            
        except Exception as e:
            logger.error(f"MusicGen generation failed: {e}")
            return None
    
    async def generate(
        self,
        mood: MoodType,
        duration_seconds: float = 10.0,
        save_path: Optional[Path] = None
    ) -> Optional[Path]:
        """
        Generate background music for a mood.
        
        Args:
            mood: Mood type to generate for
            duration_seconds: Duration of audio
            save_path: Path to save the audio
            
        Returns:
            Path to generated audio or None if failed
        """
        # Check cache first
        if mood in self._cache and self._cache[mood].exists():
            logger.debug(f"Using cached BGM for mood: {mood.value}")
            return self._cache[mood]
        
        # Run generation in thread pool
        loop = asyncio.get_event_loop()
        audio_array = await loop.run_in_executor(
            None,
            self._generate_sync,
            mood,
            duration_seconds
        )
        
        if audio_array is None:
            return None
        
        try:
            import scipy.io.wavfile as wav
            
            # Normalize audio
            audio_array = audio_array / np.max(np.abs(audio_array) + 1e-8)
            
            # Determine save path
            if save_path is None:
                self._cache_dir.mkdir(parents=True, exist_ok=True)
                save_path = self._cache_dir / f"bgm_{mood.value}.wav"
            else:
                save_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save as WAV (16-bit PCM)
            audio_int16 = (audio_array * 32767).astype(np.int16)
            wav.write(str(save_path), self._sample_rate, audio_int16)
            
            # Cache the result
            self._cache[mood] = save_path
            
            logger.info(f"BGM saved to: {save_path}")
            return save_path
            
        except Exception as e:
            logger.error(f"Failed to save BGM: {e}")
            return None
    
    async def get_or_generate(self, mood: MoodType) -> Optional[Path]:
        """
        Get cached BGM or generate new one.
        
        Args:
            mood: Mood type
            
        Returns:
            Path to BGM audio or None
        """
        # Check in-memory cache
        if mood in self._cache and self._cache[mood].exists():
            return self._cache[mood]
        
        # Check disk cache
        disk_cache = self._cache_dir / f"bgm_{mood.value}.wav"
        if disk_cache.exists():
            self._cache[mood] = disk_cache
            return disk_cache
        
        # Generate new
        return await self.generate(mood)
    
    async def preload_moods(self, moods: list[MoodType]) -> None:
        """
        Pre-generate BGM for a list of moods.
        
        Useful for warming up the cache during startup.
        
        Args:
            moods: List of moods to pre-generate
        """
        logger.info(f"Preloading BGM for moods: {[m.value for m in moods]}")
        
        for mood in moods:
            try:
                await self.get_or_generate(mood)
            except Exception as e:
                logger.error(f"Failed to preload mood {mood.value}: {e}")
    
    def get_cached_moods(self) -> list[MoodType]:
        """
        Get list of moods that are already cached.
        
        Returns:
            List of cached mood types
        """
        cached = []
        for mood in MoodType:
            cache_path = self._cache_dir / f"bgm_{mood.value}.wav"
            if cache_path.exists():
                cached.append(mood)
                self._cache[mood] = cache_path
        return cached


# Global singleton instance
bgm_engine = BGMEngine()
