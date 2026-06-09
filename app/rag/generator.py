"""app/rag/generator.py — LLM generator using text-generation pipeline."""
from __future__ import annotations
import logging
from functools import lru_cache
from app.core.config import settings

logger = logging.getLogger(__name__)


class HuggingFaceGenerator:
    def __init__(self, model_name: str, token: str = ""):
        logger.info("Loading HuggingFace model: %s", model_name)
        try:
            from transformers import pipeline
            import torch

            device = -1  # CPU

            kwargs = {}
            if token:
                kwargs["token"] = token

            self._pipe = pipeline(
                "text-generation",
                model=model_name,
                device=device,
                **kwargs,
            )
            self.model_name = model_name
            logger.info("Model loaded: %s", model_name)

        except Exception as exc:
            raise RuntimeError(
                f"Failed to load model '{model_name}': {exc}"
            ) from exc

    def generate(self, prompt: str) -> str:
        try:
            # Truncate prompt to avoid token limit errors
            prompt = prompt[:1500]

            results = self._pipe(
                prompt,
                max_new_tokens=256,
                do_sample=False,
                temperature=None,
                top_p=None,
                pad_token_id=self._pipe.tokenizer.eos_token_id,
                truncation=True,
            )

            # text-generation returns the full text including the prompt
            # Extract only the newly generated part
            full_text = results[0].get("generated_text", "")
            
            # Remove the prompt from the beginning to get only the answer
            if full_text.startswith(prompt[:100]):
                answer = full_text[len(prompt):].strip()
            else:
                answer = full_text.strip()

            if not answer:
                return "The model could not generate an answer. Try rephrasing your question."

            return answer

        except Exception as exc:
            raise RuntimeError(f"Generation error: {exc}") from exc


class OpenAIGenerator:
    def __init__(self, api_key: str, model: str):
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set in .env")
        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=api_key)
            self.model_name = model
        except ImportError as exc:
            raise RuntimeError("Run: pip install openai") from exc

    def generate(self, prompt: str) -> str:
        response = self._client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=512,
        )
        return response.choices[0].message.content.strip()


class AnthropicGenerator:
    def __init__(self, api_key: str, model: str):
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set in .env")
        try:
            import anthropic
            self._client = anthropic.Anthropic(api_key=api_key)
            self.model_name = model
        except ImportError as exc:
            raise RuntimeError("Run: pip install anthropic") from exc

    def generate(self, prompt: str) -> str:
        message = self._client.messages.create(
            model=self.model_name,
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text.strip()


@lru_cache(maxsize=1)
def get_generator():
    provider = settings.LLM_PROVIDER
    logger.info("Initialising LLM: provider=%s", provider)
    if provider == "openai":
        return OpenAIGenerator(settings.OPENAI_API_KEY, settings.OPENAI_MODEL)
    elif provider == "anthropic":
        return AnthropicGenerator(settings.ANTHROPIC_API_KEY, settings.ANTHROPIC_MODEL)
    else:
        return HuggingFaceGenerator(settings.HF_MODEL_NAME, settings.HF_TOKEN)