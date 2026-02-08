"""
VibeScript Director - Dispatcher Graph Node
Multi-modal parallel generation dispatch.
"""

import asyncio
import logging
import time
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.engines.bgm import bgm_engine
from app.engines.image_gen import image_engine
from app.engines.tts import tts_engine
from app.graph.state import GenerationState, GenerationStatus, MoodType
from app.services.character import character_service

logger = logging.getLogger(__name__)
settings = get_settings()



async def image_generation_task(
    prompt: str,
    book_id: str,
    page_num: int,
    mood: str
) -> tuple[Path | None, str]:
    """
    Background task for image generation.
    
    Runs on GPU via ThreadPool to be non-blocking.
    """
    try:
        loop = asyncio.get_running_loop()
        save_path = settings.cache_dir / "images" / f"{book_id}_p{page_num}.webp"
        
        # Run synchronous image generation in thread pool
        result_path = await loop.run_in_executor(
            None,  # Use default executor
            lambda: image_engine.generate_scene(
                text=prompt,
                mood=mood,
                save_path=save_path
            )
        )
        
        return result_path, "success"
    except Exception as e:
        logger.error(f"Image generation failed: {e}")
        return None, str(e)


async def audio_generation_task(
    narration: str,
    book_id: str,
    page_num: int,
    character_id: str
) -> tuple[bytes | None, dict[str, int], str]:
    """
    Background task for audio generation.
    
    Runs on CPU via ThreadPool to be non-blocking.
    """
    try:
        # Get voice config from character
        char = character_service.get_character(character_id)
        voice_config = char.get("voice_profile", {}) if char else {}
        
        save_path = settings.cache_dir / "audio" / f"{book_id}_p{page_num}.mp3"
        
        # TTS is already async (handles its own thread pool for Kokoro)
        result = await tts_engine.synthesize(
            text=narration,
            voice_config=voice_config,
            save_path=save_path
        )
        
        audio_data, timestamps = result
        return audio_data, timestamps, str(save_path)
    except Exception as e:
        logger.error(f"Audio generation failed: {e}")
        return None, {}, str(e)


async def bgm_task(
    current_mood: MoodType,
    text: str,
    previous_mood: MoodType | None
) -> tuple[MoodType, bool, Path | None]:
    """
    Background task for BGM mood detection and generation.
    """
    try:
        # Detect mood shift
        detected_mood, shift_detected = bgm_engine.detect_mood_shift(
            current_mood=current_mood,
            text=text,
            previous_mood=previous_mood
        )
        
        # Generate BGM if shift detected
        bgm_path = None
        if shift_detected:
            # Run blocking generation in thread pool
            loop = asyncio.get_running_loop()
            bgm_path = await loop.run_in_executor(
                None,
                lambda: bgm_engine.get_or_generate(detected_mood)
            )
        
        return detected_mood, shift_detected, bgm_path
    except Exception as e:
        logger.error(f"BGM task failed: {e}")
        return current_mood, False, None


async def dispatcher_node(state: GenerationState) -> GenerationState:
    """
    Dispatcher node: Parallel multi-modal generation.
    
    Fires image generation (GPU) and audio generation (CPU)
    at the same time for maximum efficiency.
    
    Also handles BGM mood detection and switching.
    
    Args:
        state: Current generation state
        
    Returns:
        Updated state with generated assets
    """
    start_time = time.time()
    logger.info(f"Dispatching generation for page {state.get('page_num')}")
    
    book_id = state.get("book_id", "unknown")
    page_num = state.get("page_num", 0)
    narration = state.get("narration_script", "")
    image_prompt = state.get("image_prompt", "")
    character_id = state.get("character_id", "raj")
    current_mood = state.get("current_mood", MoodType.PEACEFUL)
    previous_mood = state.get("previous_mood")
    raw_text = state.get("raw_text", "")
    
    # Create parallel tasks
    tasks = {
        "image": asyncio.create_task(
            image_generation_task(image_prompt, book_id, page_num, str(current_mood))
        ),
        "audio": asyncio.create_task(
            audio_generation_task(narration, book_id, page_num, character_id)
        ),
        "bgm": asyncio.create_task(
            bgm_task(current_mood, raw_text, previous_mood)
        )
    }
    
    # Wait for all tasks to complete
    results = {}
    errors = state.get("errors", [])
    
    try:
        # Wait with timeout
        done, pending = await asyncio.wait(
            tasks.values(),
            timeout=120.0  # 2 minute timeout
        )
        
        # Cancel any pending tasks
        for task in pending:
            task.cancel()
        
        # Collect results
        for name, task in tasks.items():
            if task in done:
                try:
                    results[name] = task.result()
                except Exception as e:
                    errors.append(f"{name}: {str(e)}")
                    results[name] = None
    
    except Exception as e:
        logger.error(f"Dispatcher failed: {e}")
        errors.append(str(e))
    
    # Extract results
    image_path = None
    image_status = GenerationStatus.FAILED
    if results.get("image"):
        path, status = results["image"]
        if path:
            image_path = str(path)
            image_status = GenerationStatus.COMPLETED
    
    audio_path = None
    timestamps = {}
    audio_status = GenerationStatus.FAILED
    if results.get("audio"):
        audio_data, ts, path = results["audio"]
        if audio_data:
            audio_path = path
            timestamps = ts
            audio_status = GenerationStatus.COMPLETED
    
    new_mood = current_mood
    mood_shift = False
    bgm_path = None
    if results.get("bgm"):
        new_mood, mood_shift, bp = results["bgm"]
        if bp:
            bgm_path = str(bp)
    
    generation_time = int((time.time() - start_time) * 1000)
    
    # Determine overall status
    overall_status = GenerationStatus.COMPLETED
    if image_status == GenerationStatus.FAILED and audio_status == GenerationStatus.FAILED:
        overall_status = GenerationStatus.FAILED
    
    logger.info(f"Dispatch complete in {generation_time}ms (img: {image_status}, audio: {audio_status})")
    
    return {
        **state,
        "image_path": image_path,
        "image_status": image_status,
        "audio_path": audio_path,
        "audio_status": audio_status,
        "word_timestamps": timestamps,
        "current_mood": new_mood,
        "mood_shift_detected": mood_shift,
        "bgm_path": bgm_path,
        "status": overall_status,
        "generation_time_ms": generation_time,
        "errors": errors
    }
