from functools import lru_cache

from config import settings
from llm.base import LLMProvider, LLMRequestError
from llm.openrouter_provider import OpenRouterProvider
from llm.gemini_provider import GeminiProvider


@lru_cache(maxsize=1)
def get_llm_provider() -> LLMProvider:
    """Returns the single configured LLM provider. Provider/model come only from env
    (LLM_PROVIDER / LLM_MODEL) — never chosen or switched at runtime by agent code."""
    provider = settings.llm_provider.lower()

    if provider == "openrouter":
        return OpenRouterProvider(
            api_key=settings.openrouter_api_key,
            model=settings.llm_model,
            base_url=settings.openrouter_base_url,
        )
    if provider == "gemini":
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            base_url=settings.gemini_base_url,
        )

    raise LLMRequestError(
        f"Unknown LLM_PROVIDER '{settings.llm_provider}'. Must be 'openrouter' or 'gemini'."
    )
