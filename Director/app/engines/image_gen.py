"""
VibeScript Director - Image Generation Engine
SDXL Turbo for fast, high-quality image generation on GPU.
"""

import io
import logging
from pathlib import Path
from typing import Optional

from PIL import Image

from app.config import get_settings
from app.engines.model_manager import ModelType, model_manager

logger = logging.getLogger(__name__)


class ImageEngine:
    """
    Image generation engine using SDXL Turbo.
    
    Optimized for RTX 3050 (4GB VRAM) with aggressive memory management:
    - Model CPU offloading for dynamic layer management
    - VAE slicing and tiling for large images
    - Attention slicing for reduced memory usage
    - FP16 precision for speed
    """
    
    def __init__(self) -> None:
        """Initialize the image engine."""
        self.settings = get_settings()
        self._pipe = None
        self._loaded = False
    
    def load(self) -> None:
        """Load the image generation model onto GPU."""
        if model_manager.is_loaded(ModelType.IMAGE):
            self._pipe = model_manager.get_model(ModelType.IMAGE)
            self._loaded = True
            return
        
        # Prepare GPU memory
        model_manager.prepare_for_task("image_gen")
        
        try:
            import torch
            from diffusers import AutoPipelineForText2Image
        except ImportError:
            logger.error("diffusers not installed. Install with: pip install diffusers")
            raise
        
        logger.info(f"Loading SDXL Turbo: {self.settings.image_model_id}")
        
        # Determine device and dtype
        device = self.settings.image_device
        if device == "cuda" and not torch.cuda.is_available():
            logger.warning("CUDA not available, falling back to CPU")
            device = "cpu"
        
        dtype = torch.float16 if device == "cuda" else torch.float32
        
        # Load the pipeline with fp16 variant for faster loading
        try:
            self._pipe = AutoPipelineForText2Image.from_pretrained(
                self.settings.image_model_id,
                torch_dtype=dtype,
                variant="fp16" if device == "cuda" else None,
                use_safetensors=True,
                cache_dir=str(self.settings.hf_home),
                low_cpu_mem_usage=True,
            )
        except Exception as e:
            # Fallback without variant if fp16 files not available
            logger.debug(f"fp16 variant not available, loading full model: {e}")
            self._pipe = AutoPipelineForText2Image.from_pretrained(
                self.settings.image_model_id,
                torch_dtype=dtype,
                use_safetensors=True,
                cache_dir=str(self.settings.hf_home),
                low_cpu_mem_usage=True,
            )
        
        # Apply GPU optimizations for 4GB VRAM
        if device == "cuda":
            logger.info("Applying GPU optimizations for 4GB VRAM...")
            
            # 1. Enable model CPU offload - crucial for 4GB cards
            # This dynamically moves model layers to CPU when not in use
            self._pipe.enable_model_cpu_offload()
            
            # 2. Enable VAE slicing - processes images in slices
            try:
                self._pipe.enable_vae_slicing()
            except AttributeError:
                logger.debug("VAE slicing not supported")
            
            # 3. Enable VAE tiling - for large images
            try:
                self._pipe.enable_vae_tiling()
            except AttributeError:
                logger.debug("VAE tiling not supported")
            
            # 4. Enable attention slicing - reduces memory for attention layers
            try:
                self._pipe.enable_attention_slicing("max")
            except AttributeError:
                logger.debug("Attention slicing not supported")
            
            # 5. Optional: xformers for even better performance
            # Uncomment if you have xformers installed
            # try:
            #     self._pipe.enable_xformers_memory_efficient_attention()
            #     logger.info("xformers memory efficient attention enabled")
            # except Exception:
            #     logger.debug("xformers not available")
            
            logger.info("✓ GPU optimizations applied successfully")
        else:
            # For CPU, just move it there
            self._pipe = self._pipe.to(device)
        
        # Calculate memory usage
        memory_mb = 0.0
        if device == "cuda":
            import torch
            memory_mb = torch.cuda.memory_allocated() / 1024**2
        
        # Register with model manager
        model_manager.register_model(
            model_type=ModelType.IMAGE,
            model=self._pipe,
            device=device,
            memory_mb=memory_mb
        )
        
        self._loaded = True
        logger.info(f"✓ SDXL Turbo loaded on {device} ({memory_mb:.0f}MB VRAM)")
    
    def unload(self) -> None:
        """Unload the image model from GPU."""
        model_manager.unload_model(ModelType.IMAGE)
        self._pipe = None
        self._loaded = False
    
    def _ensure_loaded(self) -> None:
        """Ensure model is loaded before generation."""
        if not self._loaded or self._pipe is None:
            self.load()
    
    def generate(
        self,
        prompt: str,
        negative_prompt: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        num_steps: Optional[int] = None,
        guidance_scale: float = 0.0,
        seed: Optional[int] = None
    ) -> Image.Image:
        """
        Generate an image from text prompt.
        
        Args:
            prompt: Text description of the image
            negative_prompt: What to avoid in the image
            width: Image width (default from settings)
            height: Image height (default from settings)
            num_steps: Inference steps (1-4 for SDXL Turbo)
            guidance_scale: CFG scale (0.0 for turbo models, they ignore this)
            seed: Random seed for reproducibility
            
        Returns:
            PIL Image
        """
        self._ensure_loaded()
        
        import torch
        
        # Use defaults from settings
        width = width or self.settings.image_width
        height = height or self.settings.image_height
        num_steps = num_steps or self.settings.image_steps
        
        # SDXL Turbo requires guidance_scale=0.0 and timestep_spacing="trailing"
        # It's trained for 1-4 steps only
        if num_steps > 4:
            logger.warning(f"SDXL Turbo works best with 1-4 steps, got {num_steps}")
        
        # Set up generator for reproducibility
        # Use CPU generator for consistent results across devices and to avoid offloading conflicts
        generator = None
        if seed is not None:
            generator = torch.Generator(device="cpu").manual_seed(seed)
        
        # Default negative prompt for quality
        if negative_prompt is None:
            negative_prompt = "blurry, low quality, distorted, ugly, bad anatomy"
        
        logger.debug(f"Generating image: {prompt[:50]}...")
        
        # Generate with SDXL Turbo settings
        result = self._pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            num_inference_steps=num_steps,
            guidance_scale=guidance_scale,  # Must be 0.0 for turbo
            generator=generator
        )
        
        return result.images[0]
    
    def generate_and_save(
        self,
        prompt: str,
        save_path: Path,
        **kwargs
    ) -> Path:
        """
        Generate image and save to file.
        
        Args:
            prompt: Text description
            save_path: Path to save the image
            **kwargs: Additional arguments for generate()
            
        Returns:
            Path to saved image
        """
        image = self.generate(prompt, **kwargs)
        
        # Ensure directory exists
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save as WebP for efficiency
        if save_path.suffix.lower() != ".webp":
            save_path = save_path.with_suffix(".webp")
        
        image.save(save_path, "WEBP", quality=85)
        logger.info(f"Image saved to: {save_path}")
        
        return save_path
    
    def generate_scene(
        self,
        text: str,
        mood: str,
        style: str = "cinematic",
        save_path: Optional[Path] = None
    ) -> Image.Image | Path:
        """
        Generate a scene image from story text.
        
        Args:
            text: Story text describing the scene
            mood: Mood of the scene
            style: Art style to use
            save_path: Optional path to save
            
        Returns:
            PIL Image or Path if saved
        """
        # Build prompt with style modifiers
        style_modifiers = {
            "cinematic": "cinematic lighting, dramatic shadows, film still",
            "painterly": "oil painting style, artistic, expressive brushstrokes",
            "illustration": "digital illustration, detailed, vibrant colors",
            "noir": "noir style, high contrast, black and white, dramatic",
            "fantasy": "fantasy art, magical atmosphere, ethereal lighting"
        }
        
        mood_modifiers = {
            "peaceful": "serene, calm atmosphere, soft lighting",
            "tension": "tense atmosphere, dramatic shadows, uneasy",
            "action": "dynamic, motion blur, intense",
            "romantic": "warm colors, soft focus, intimate",
            "mysterious": "mysterious fog, shadows, enigmatic"
        }
        
        # Combine prompt elements
        base_style = style_modifiers.get(style, style_modifiers["cinematic"])
        mood_style = mood_modifiers.get(mood, "")
        
        prompt = f"{text[:200]}, {base_style}, {mood_style}, masterpiece, high quality"
        
        if save_path:
            return self.generate_and_save(prompt, save_path)
        return self.generate(prompt)


# Global singleton instance
image_engine = ImageEngine()
