import httpx

from llm.base import LLMProvider, LLMQuotaExceededError, LLMRequestError


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str, base_url: str):
        if not api_key:
            raise LLMRequestError(
                "GEMINI_API_KEY is not configured. Set it in backend/.env — "
                "live LLM calls cannot proceed without real credentials."
            )
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def _complete(self, system_prompt: str, user_prompt: str) -> str:
        try:
            resp = httpx.post(
                f"{self.base_url}/models/{self.model}:generateContent",
                params={"key": self.api_key},
                headers={"Content-Type": "application/json"},
                json={
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": 0.2},
                },
                timeout=60.0,
            )
        except httpx.TimeoutException as exc:
            raise LLMRequestError(f"Gemini request timed out: {exc}") from exc
        except httpx.HTTPError as exc:
            raise LLMRequestError(f"Gemini request failed: {exc}") from exc

        if resp.status_code == 429:
            raise LLMQuotaExceededError(
                f"Gemini rate limit / free-tier quota exceeded for model {self.model}: {resp.text[:300]}"
            )
        if resp.status_code >= 400:
            raise LLMRequestError(
                f"Gemini returned HTTP {resp.status_code} for model {self.model}: {resp.text[:500]}"
            )

        data = resp.json()
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as exc:
            raise LLMRequestError(f"Unexpected Gemini response shape: {data}") from exc
