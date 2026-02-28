"""
LLM abstraction layer using litellm.

Supports: Anthropic (Claude), OpenAI (GPT-4o), Ollama (local).
Provider and model are configured via LLM_PROVIDER and LLM_MODEL env vars.

The service exposes two methods:
  - stream(): async generator yielding text chunks (for SSE streaming)
  - generate(): returns the complete response string (convenience wrapper)
"""

import asyncio
import logging
from collections.abc import AsyncGenerator

import litellm
from litellm import acompletion

from app.config import LLM_MODEL, LLM_PROVIDER

logger = logging.getLogger(__name__)

# litellm expects the model string in format "provider/model" for some providers.
# We build the canonical litellm model identifier here.
def _litellm_model_id() -> str:
    provider = LLM_PROVIDER.lower()
    model = LLM_MODEL

    if provider == "anthropic":
        # litellm recognizes "claude-*" models natively
        return model
    elif provider == "openai":
        return model
    elif provider == "ollama":
        # litellm uses "ollama/<model>" format
        if not model.startswith("ollama/"):
            return f"ollama/{model}"
        return model
    else:
        # Fall back to passing through whatever is configured
        return model


_MODEL_ID = _litellm_model_id()

# Suppress litellm's verbose logging in production
litellm.suppress_debug_info = True


class LLMService:
    """Wrapper around litellm for streaming and non-streaming LLM calls."""

    def __init__(self, max_tokens: int = 500, timeout: float = 30.0):
        self.max_tokens = max_tokens
        self.timeout = timeout

    async def stream(
        self,
        system_prompt: str,
        user_message: str,
    ) -> AsyncGenerator[str, None]:
        """
        Stream LLM response as text chunks.

        Yields:
            str: Each text chunk as it arrives from the LLM.

        Raises:
            asyncio.TimeoutError: If the LLM does not respond within self.timeout seconds.
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        logger.info("LLM stream start | model=%s | user_msg_len=%d", _MODEL_ID, len(user_message))

        try:
            response = await asyncio.wait_for(
                acompletion(
                    model=_MODEL_ID,
                    messages=messages,
                    max_tokens=self.max_tokens,
                    stream=True,
                ),
                timeout=self.timeout,
            )
            async for chunk in response:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    yield delta.content
        except asyncio.TimeoutError:
            logger.warning("LLM stream timed out after %.1fs", self.timeout)
            yield "\n\n[The AI assistant took too long to respond. Please continue to the next question.]"
        except Exception:
            logger.exception("LLM stream error")
            yield "\n\n[An error occurred. Please continue to the next question.]"

    async def generate(
        self,
        system_prompt: str,
        user_message: str,
    ) -> tuple[str, str]:
        """
        Non-streaming LLM call. Returns (response_text, model_id).
        Used for internal/admin purposes; the chat interface uses stream().
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]

        logger.info("LLM generate | model=%s", _MODEL_ID)

        try:
            response = await asyncio.wait_for(
                acompletion(
                    model=_MODEL_ID,
                    messages=messages,
                    max_tokens=self.max_tokens,
                    stream=False,
                ),
                timeout=self.timeout,
            )
            text = response.choices[0].message.content or ""
            model_used = response.model or _MODEL_ID
            return text, model_used
        except asyncio.TimeoutError:
            logger.warning("LLM generate timed out")
            return "[Response timed out]", _MODEL_ID
        except Exception:
            logger.exception("LLM generate error")
            return "[Error generating response]", _MODEL_ID


# Module-level singleton
llm_service = LLMService()
