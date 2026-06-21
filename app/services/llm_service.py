import json
import logging
import httpx
from typing import Dict, Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)

class LLMProviderError(Exception):
    """Raised when all configured LLM providers fail or produce invalid outputs."""
    pass

class LLMService:
    def __init__(self):
        self.settings = get_settings()

    async def _call_openai_compatible(
        self, api_key: str, base_url: str, model: str, prompt: str
    ) -> str:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        if "openrouter" in base_url.lower():
            headers["HTTP-Referer"] = "http://localhost:8000"
            headers["X-Title"] = "CareerFit AI"

        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }

        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(base_url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def generate_text(self, prompt: str) -> str:
        """
        Generate text using the configured LLM provider with failover.
        Failover order:
        1. Groq (Primary Model)
        2. Groq (Fallback Model)
        3. OpenRouter (Primary Model)
        """
        if not self.settings.ENABLE_REMOTE_AI:
            raise LLMProviderError("Remote AI is disabled via config.")

        provider = self.settings.LLM_PROVIDER.lower()
        if provider == "local":
            raise LLMProviderError("LLM Provider is explicitly set to 'local'.")

        groq_key = self.settings.GROQ_API_KEY.get_secret_value() if self.settings.GROQ_API_KEY else ""
        openrouter_key = self.settings.OPENROUTER_API_KEY.get_secret_value() if self.settings.OPENROUTER_API_KEY else ""
        
        errors = []

        # 1. Groq Primary
        if groq_key:
            try:
                logger.info("Attempting LLM generation with Groq (Primary: %s)", self.settings.GROQ_MODEL)
                return await self._call_openai_compatible(
                    groq_key, "https://api.groq.com/openai/v1/chat/completions",
                    self.settings.GROQ_MODEL, prompt
                )
            except Exception as e:
                logger.warning("Groq Primary failed: %s", e)
                errors.append(f"Groq {self.settings.GROQ_MODEL}: {e}")

            # 2. Groq Fallback
            try:
                logger.info("Attempting LLM generation with Groq (Fallback: %s)", self.settings.GROQ_FALLBACK_MODEL)
                return await self._call_openai_compatible(
                    groq_key, "https://api.groq.com/openai/v1/chat/completions",
                    self.settings.GROQ_FALLBACK_MODEL, prompt
                )
            except Exception as e:
                logger.warning("Groq Fallback failed: %s", e)
                errors.append(f"Groq {self.settings.GROQ_FALLBACK_MODEL}: {e}")

        # 3. OpenRouter
        if openrouter_key:
            try:
                logger.info("Attempting LLM generation with OpenRouter (%s)", self.settings.OPENROUTER_MODEL)
                return await self._call_openai_compatible(
                    openrouter_key, "https://openrouter.ai/api/v1/chat/completions",
                    self.settings.OPENROUTER_MODEL, prompt
                )
            except Exception as e:
                logger.warning("OpenRouter failed: %s", e)
                errors.append(f"OpenRouter {self.settings.OPENROUTER_MODEL}: {e}")
                
        raise LLMProviderError(f"All LLM providers failed. Errors: {'; '.join(errors)}")

    async def generate_json(self, prompt: str) -> Dict[str, Any]:
        """Generate JSON output using the LLM with failover."""
        # Append an explicit JSON instruction
        json_prompt = prompt + "\n\nCRITICAL: You must return ONLY valid JSON. Do not include markdown blocks like ```json or any other text."
        
        text = await self.generate_text(json_prompt)
        text = text.strip()
        
        # Clean markdown code block formatting if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]
                
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.error("Failed to parse LLM output as JSON: %s\nOutput:\n%s", e, text)
            raise LLMProviderError("LLM produced invalid JSON.")
