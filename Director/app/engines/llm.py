"""
VibeScript Director - LLM Engine
Local Llama-3.2-3B inference using llama-cpp-python.
"""

import logging
from pathlib import Path
from typing import Any, Optional

from huggingface_hub import hf_hub_download

from app.config import get_settings
from app.engines.model_manager import ModelType, model_manager

logger = logging.getLogger(__name__)


class LLMEngine:
    """
    LLM inference engine using Llama-3.2-3B on CPU.
    
    Uses llama-cpp-python for efficient CPU inference.
    Model is loaded lazily on first use.
    """
    
    def __init__(self) -> None:
        """Initialize the LLM engine."""
        self.settings = get_settings()
        self._groq_client = None
    
    def load(self) -> None:
        """Initialize the Groq client."""
        if self._groq_client is not None:
            return
            
        if not self.settings.groq_api_key:
            logger.error("Groq API key missing. Cannot use LLM.")
            return

        try:
            from groq import Groq
            logger.info("Initializing Groq client...")
            self._groq_client = Groq(api_key=self.settings.groq_api_key)
            
            # Register light model (metadata mostly)
            model_manager.register_model(
                model_type=ModelType.LLM,
                model=self._groq_client,
                device="cloud",
                memory_mb=10
            )
            logger.info(f"Groq loaded (Model: {self.settings.groq_model})")
        except ImportError:
            logger.error("Groq library not installed.")
        except Exception as e:
            logger.error(f"Failed to initialize Groq: {e}")
    
    def unload(self) -> None:
        """Clear Groq client reference."""
        model_manager.unload_model(ModelType.LLM)
        self._groq_client = None
    
    def _ensure_loaded(self) -> None:
        """Ensure Groq client is initialized."""
        if self._groq_client is None:
            self.load()
    
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 1024,
        temperature: float = 0.7,
        stop: Optional[list[str]] = None
    ) -> str:
        """
        Generate text completion using Groq Cloud.
        """
        self._ensure_loaded()
        
        if not self._groq_client:
            raise RuntimeError("Groq client not initialized. Check GROQ_API_KEY in .env")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        try:
            completion = self._groq_client.chat.completions.create(
                messages=messages,
                model=self.settings.groq_model,
                max_tokens=max_tokens,
                temperature=temperature,
                stop=stop
            )
            return completion.choices[0].message.content
        except Exception as e:
            logger.error(f"Groq generation failed: {e}")
            raise RuntimeError(f"Groq API Error: {e}")
    
    def analyze_vibe(self, text: str) -> dict[str, Any]:
        """
        Analyze text for genre, mood, and themes.
        
        Args:
            text: Sample text from the book
            
        Returns:
            Dict with genre, mood, themes, complexity
        """
        system_prompt = """You are a literary analyst. Analyze the given text and provide:
1. Primary genre (e.g., Mystery, Romance, Fantasy)
2. Mood (e.g., Suspenseful, Romantic, Dark)
3. Key themes (list 2-3)
4. Complexity (simple, moderate, complex)
5. Visual Style (e.g., "Film Noir, High Contrast, Black and White", "Ghibli style, vibrant colors, nature focus")
6. Main Character Visuals (e.g., "Young Indian man, sharp stubble, hoodie", "Elderly woman, traditional saree, glasses")

Respond in JSON format only:
{"primary_genre": "...", "mood": "...", "themes": ["...", "..."], "complexity": "...", "visual_style": "...", "character_visuals": "..."}"""
        
        prompt = f"Analyze this text:\n\n{text[:2000]}"  # Limit text length
        
        response = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=200,
            temperature=0.3
        )
        
        # Parse JSON response
        import json
        try:
            # Find JSON in response
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except json.JSONDecodeError:
            pass
        
        # Fallback
        return {
            "primary_genre": "Unknown",
            "mood": "Neutral",
            "themes": [],
            "complexity": "moderate",
            "visual_style": "Cinematic, realistic lighting, highly detailed",
            "character_visuals": "A generic protagonist"
        }
    
    def extract_facts(self, text: str, existing_facts: list[dict]) -> list[dict]:
        """
        Extract narrative facts from page text.
        
        Args:
            text: Page text
            existing_facts: List of already known facts
            
        Returns:
            List of new facts as dicts
        """
        facts_str = "\n".join([f"- {f['content']}" for f in existing_facts[-10:]])
        
        system_prompt = f"""You are a story analyst. Extract 2-3 NEW key facts from the text.
Focus on: characters, locations, events, important objects, relationships.

Known facts:
{facts_str}

Only extract NEW information not already known. Respond in JSON format:
[{{"type": "character|location|event|object|relationship", "content": "...", "importance": 1-10}}]"""
        
        response = self.generate(
            prompt=f"Extract facts from:\n\n{text}",
            system_prompt=system_prompt,
            max_tokens=300,
            temperature=0.3
        )
        
        # Parse JSON response
        import json
        try:
            start = response.find("[")
            end = response.rfind("]") + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except json.JSONDecodeError:
            pass
        
        return []
    
    def generate_script(
        self,
        text: str,
        character_prompt: str,
        world_facts: list[dict]
    ) -> str:
        """
        Generate narration script with tone tags.
        
        Args:
            text: Original page text
            character_prompt: Character's system prompt
            world_facts: Relevant world facts for context
            
        Returns:
            Narration script with tone tags like [Sigh], [Shocked]
        """
        facts_str = "\n".join([f"- {f['content']}" for f in world_facts[-5:]])
        
        system_prompt = f"""{character_prompt}

Story Context:
{facts_str}

Instructions:
1. Rewrite the text as a narration script
2. Add emotional tone tags at appropriate moments: [Sigh], [Shocked], [Whisper], [Excited], [Thoughtful], [Dramatic], etc.
3. Add your signature reactions when appropriate
4. Keep the essence of the original text
5. Make it engaging and immersive for audio narration"""
        
        response = self.generate(
            prompt=f"Narrate this passage:\n\n{text}",
            system_prompt=system_prompt,
            max_tokens=1500,
            temperature=0.7
        )
        
        return response
    
    def generate_image_prompt(
        self,
        text: str,
        mood: str,
        visual_context: Optional[dict] = None,
        story_context: Optional[list[dict]] = None
    ) -> str:
        """
        Generate an image prompt from text.
        
        Args:
            text: Page text
            mood: Current mood
            visual_context: Optional dict with 'visual_style' and 'character_visuals'
            story_context: Optional list of facts/events for context
            
        Returns:
            Image generation prompt
        """
        system_prompt = """You are a visual artist. Create an image prompt for the scene described.

Requirements:
1. Describe the main visual elements described in the text
2. Include atmosphere and lighting matching the mood
3. Specify an art style (cinematic, painterly, dramatic, etc.)
4. Keep it concise (50-100 words)
5. INTEGRATE the provided Visual Context (style and character look) if available.
6. Ensure the image is DISTINCT from previous scenes by focusing on the specific action/location of THIS page.

Format: Just the image description, no prefixes."""
        
        context_str = ""
        if visual_context:
            style = visual_context.get("visual_style", "")
            chars = visual_context.get("character_visuals", "")
            context_str = f"\n\nVisual Context (MUST FOLLOW):\nStyle: {style}\nMain Character Look: {chars}"
            
        history_str = ""
        if story_context:
            facts = "\n".join([f"- {f['content']}" for f in story_context[-3:]])
            history_str = f"\n\nPrevious Events (Context):\n{facts}"
        
        prompt = f"Mood: {mood}{context_str}{history_str}\n\nCurrent Scene:\n{text[:500]}"
        
        response = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            max_tokens=150,
            temperature=0.8
        )
        
        return response.strip()


# Global singleton instance
llm_engine = LLMEngine()
