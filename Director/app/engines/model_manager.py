"""
VibeScript Director - Model Manager
Smart loading/unloading of AI models for memory efficiency.
"""

import gc
import logging
from dataclasses import dataclass, field
from enum import Enum
from threading import Lock
from typing import Any, Optional

import torch

from app.config import get_settings

logger = logging.getLogger(__name__)


class ModelType(str, Enum):
    """Types of models managed by the system."""
    
    LLM = "llm"
    IMAGE = "image"
    TTS_GLOBAL = "tts_global"
    TTS_INDIC = "tts_indic"
    BGM = "bgm"


@dataclass
class LoadedModel:
    """Container for a loaded model."""
    
    model_type: ModelType
    model: Any
    device: str
    memory_mb: float = 0.0
    metadata: dict = field(default_factory=dict)


class ModelManager:
    """
    Manages AI model loading/unloading to prevent memory issues.
    
    Strategy for RTX 3050 (4GB VRAM) + 16GB RAM:
    - GPU: Only image generation model (loaded on-demand)
    - CPU: LLM, TTS, BGM (can run in parallel)
    
    GPU models are mutually exclusive - only one loaded at a time.
    CPU models can all be loaded simultaneously.
    """
    
    _instance: Optional["ModelManager"] = None
    _lock = Lock()
    
    def __new__(cls) -> "ModelManager":
        """Singleton pattern to ensure only one manager exists."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self) -> None:
        """Initialize the model manager."""
        if self._initialized:
            return
            
        self.settings = get_settings()
        self._models: dict[ModelType, LoadedModel] = {}
        self._gpu_model: Optional[ModelType] = None
        self._model_lock = Lock()
        self._initialized = True
        
        # Check GPU availability
        self.gpu_available = torch.cuda.is_available()
        if self.gpu_available:
            self.gpu_name = torch.cuda.get_device_name(0)
            self.gpu_memory_total = torch.cuda.get_device_properties(0).total_memory / 1024**2
            logger.info(f"GPU detected: {self.gpu_name} ({self.gpu_memory_total:.0f}MB)")
        else:
            logger.warning("No GPU detected, all models will run on CPU")
    
    def get_gpu_memory_free(self) -> float:
        """Get free GPU memory in MB."""
        if not self.gpu_available:
            return 0.0
        return (
            torch.cuda.get_device_properties(0).total_memory - 
            torch.cuda.memory_allocated(0)
        ) / 1024**2
    
    def is_loaded(self, model_type: ModelType) -> bool:
        """Check if a model is currently loaded."""
        return model_type in self._models
    
    def get_model(self, model_type: ModelType) -> Optional[Any]:
        """Get a loaded model, returns None if not loaded."""
        if model_type in self._models:
            return self._models[model_type].model
        return None
    
    def _clear_gpu_memory(self) -> None:
        """Clear GPU memory and cache."""
        if not self.gpu_available:
            return
            
        gc.collect()
        torch.cuda.empty_cache()
        torch.cuda.synchronize()
        logger.debug(f"GPU memory freed. Available: {self.get_gpu_memory_free():.0f}MB")
    
    def unload_model(self, model_type: ModelType) -> None:
        """Unload a specific model from memory."""
        with self._model_lock:
            if model_type not in self._models:
                return
                
            loaded = self._models[model_type]
            logger.info(f"Unloading {model_type.value} from {loaded.device}")
            
            # Delete model references
            del loaded.model
            del self._models[model_type]
            
            # Clear GPU if it was a GPU model
            if loaded.device == "cuda":
                self._gpu_model = None
                self._clear_gpu_memory()
            
            gc.collect()
    
    def unload_gpu_models(self) -> None:
        """Unload any model currently on GPU."""
        with self._model_lock:
            if self._gpu_model is not None:
                self.unload_model(self._gpu_model)
    
    def unload_all(self) -> None:
        """Unload all models from memory."""
        model_types = list(self._models.keys())
        for model_type in model_types:
            self.unload_model(model_type)
    
    def register_model(
        self,
        model_type: ModelType,
        model: Any,
        device: str,
        memory_mb: float = 0.0,
        metadata: Optional[dict] = None
    ) -> None:
        """Register a loaded model with the manager."""
        with self._model_lock:
            # If it's a GPU model, track it
            if device == "cuda":
                # Unload any existing GPU model first
                if self._gpu_model is not None and self._gpu_model != model_type:
                    self.unload_model(self._gpu_model)
                self._gpu_model = model_type
            
            self._models[model_type] = LoadedModel(
                model_type=model_type,
                model=model,
                device=device,
                memory_mb=memory_mb,
                metadata=metadata or {}
            )
            logger.info(f"Registered {model_type.value} on {device} ({memory_mb:.0f}MB)")
    
    def get_status(self) -> list[dict]:
        """Get status of all models for health check."""
        status = []
        for model_type in ModelType:
            if model_type in self._models:
                loaded = self._models[model_type]
                status.append({
                    "name": model_type.value,
                    "loaded": True,
                    "device": loaded.device,
                    "memory_mb": loaded.memory_mb
                })
            else:
                status.append({
                    "name": model_type.value,
                    "loaded": False,
                    "device": "none",
                    "memory_mb": 0.0
                })
        return status
    
    def prepare_for_task(self, task: str) -> None:
        """
        Prepare memory for a specific task.
        
        Tasks:
        - "image_gen": Ensure GPU is free for image model
        - "inference": Ensure LLM is loaded
        - "tts": Ensure TTS is loaded
        """
        if task == "image_gen":
            # Clear GPU for image generation
            if self._gpu_model is not None and self._gpu_model != ModelType.IMAGE:
                self.unload_gpu_models()
                self._clear_gpu_memory()
        
        elif task == "inference":
            # LLM runs on CPU, just check memory
            gc.collect()
        
        elif task == "tts":
            # TTS runs on CPU
            gc.collect()

    async def preload_all(self) -> None:
        """
        Preload all models to avoid startup latency.
        """
        import asyncio
        logger.info("Preloading all models...")
        
        # Import engines here to avoid circular imports
        from app.engines.llm import llm_engine
        from app.engines.image_gen import image_engine
        from app.engines.bgm import bgm_engine
        from app.engines.tts import tts_engine
        
        loop = asyncio.get_running_loop()
        
        # Preloading LLM is no longer needed since it's a cloud service (Groq)
            
        # Load Image Model (GPU) - Run in thread to avoid blocking loop
        try:
            logger.info("Preloading Image Model (Background)...")
            await loop.run_in_executor(None, image_engine.load)
        except Exception as e:
            logger.error(f"Failed to preload Image Model: {e}")
            
        # Load BGM (CPU)
        try:
            logger.info("Preloading BGM (Background)...")
            await loop.run_in_executor(None, bgm_engine.load)
        except Exception as e:
            logger.error(f"Failed to preload BGM: {e}")
            
        # Load TTS (CPU)
        try:
            logger.info("Preloading TTS (Background)...")
            await loop.run_in_executor(None, tts_engine.load_kokoro)
        except Exception as e:
            logger.error(f"Failed to preload TTS: {e}")
            
        logger.info("All models preloaded!")


# Global singleton instance
model_manager = ModelManager()
