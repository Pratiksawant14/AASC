import httpx

from llm.base import LLMProvider, LLMQuotaExceededError, LLMRequestError


class OpenRouterProvider(LLMProvider):
    name = "openrouter"

    def __init__(self, api_key: str, model: str, base_url: str):
        if not api_key:
            raise LLMRequestError(
                "OPENROUTER_API_KEY is not configured. Set it in backend/.env — "
                "live LLM calls cannot proceed without real credentials."
            )
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def _complete(self, system_prompt: str, user_prompt: str) -> str:
        try:
            resp = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.2,
                },
                timeout=60.0,
            )
        except httpx.TimeoutException as exc:
            raise LLMRequestError(f"OpenRouter request timed out: {exc}") from exc
        except httpx.HTTPError as exc:
            raise LLMRequestError(f"OpenRouter request failed: {exc}") from exc

        if resp.status_code == 429:
            raise LLMQuotaExceededError(
                f"OpenRouter rate limit / free-tier quota exceeded for model {self.model}: {resp.text[:300]}"
            )
        if resp.status_code >= 400:
            raise LLMRequestError(
                f"OpenRouter returned HTTP {resp.status_code} for model {self.model}: {resp.text[:500]}"
            )

        data = resp.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise LLMRequestError(f"Unexpected OpenRouter response shape: {data}") from exc
