import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Base class for all LLM-layer failures. Always surfaced to the caller — never swallowed."""


class LLMQuotaExceededError(LLMError):
    """Raised when the provider reports rate-limit/quota exhaustion. Caller must NOT silently retry
    or switch provider — this must propagate to the UI as a visible error."""


class LLMRequestError(LLMError):
    """Raised on any other provider-side failure (network, auth, bad request, timeout)."""


class LLMInvalidResponseError(LLMError):
    """Raised when the provider responded successfully but the content did not parse into the
    expected structured schema. The LLM is never allowed to silently fail validation and proceed."""


@dataclass
class LLMCallRecord:
    provider: str
    model: str
    prompt_version: str
    raw_output: str
    duration_ms: int


class LLMProvider(ABC):
    name: str

    @abstractmethod
    def _complete(self, system_prompt: str, user_prompt: str) -> str:
        """Returns the raw text completion from the provider. Must raise LLMQuotaExceededError or
        LLMRequestError on failure — must never return a fabricated success string."""

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
        prompt_version: str,
        max_attempts: int = 1,
    ) -> tuple[T, LLMCallRecord]:
        """Calls the provider and validates the JSON response against `schema`.

        max_attempts controls EXPLICIT retry only (per-call, bounded, never a silent loop).
        Default is 1 (no retry) to conserve free-tier quota; callers may pass 2 to allow one
        explicit retry on a malformed (not quota-exceeded) response.
        """
        import time

        last_error: Exception | None = None
        for attempt in range(1, max_attempts + 1):
            start = time.monotonic()
            raw = self._complete(system_prompt, user_prompt)
            duration_ms = int((time.monotonic() - start) * 1000)
            record = LLMCallRecord(
                provider=self.name,
                model=getattr(self, "model", "unknown"),
                prompt_version=prompt_version,
                raw_output=raw,
                duration_ms=duration_ms,
            )
            try:
                parsed = _extract_json(raw)
                return schema.model_validate(parsed), record
            except (ValidationError, ValueError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt >= max_attempts:
                    raise LLMInvalidResponseError(
                        f"{self.name} response did not match schema {schema.__name__} "
                        f"after {attempt} attempt(s): {exc}. Raw output: {(raw or '')[:500]}"
                    ) from exc
        raise LLMInvalidResponseError(str(last_error))


def _extract_json(text: str | None) -> dict:
    if not text:
        raise ValueError("Empty response from LLM provider")
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group(0))
    raise ValueError("No JSON object found in LLM response")
