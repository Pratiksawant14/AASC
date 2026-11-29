"""LLM provider contract tests. Covers Scenario F: the LLM provider fails during impact analysis.
Uses a fake in-test provider only (per project rule: mocks are allowed in automated tests, never
in the running application) — no real network call is made here."""
import pytest
from pydantic import BaseModel

from llm.base import LLMProvider, LLMQuotaExceededError, LLMRequestError, LLMInvalidResponseError


class _DummySchema(BaseModel):
    value: str


class _AlwaysFailsProvider(LLMProvider):
    name = "dummy"
    model = "dummy-model"

    def __init__(self, failure: Exception):
        self._failure = failure

    def _complete(self, system_prompt: str, user_prompt: str) -> str:
        raise self._failure


class _ReturnsGarbageProvider(LLMProvider):
    name = "dummy"
    model = "dummy-model"

    def _complete(self, system_prompt: str, user_prompt: str) -> str:
        return "this is not json at all"


class _ReturnsValidProvider(LLMProvider):
    name = "dummy"
    model = "dummy-model"

    def _complete(self, system_prompt: str, user_prompt: str) -> str:
        return '{"value": "ok"}'


def test_quota_exceeded_propagates_not_swallowed():
    """Scenario F: when the provider reports quota exhaustion, the error must propagate visibly —
    never be caught and replaced with a fabricated successful response."""
    provider = _AlwaysFailsProvider(LLMQuotaExceededError("free tier exhausted"))
    with pytest.raises(LLMQuotaExceededError):
        provider.generate_structured("sys", "user", _DummySchema, prompt_version="v1")


def test_request_error_propagates():
    provider = _AlwaysFailsProvider(LLMRequestError("network down"))
    with pytest.raises(LLMRequestError):
        provider.generate_structured("sys", "user", _DummySchema, prompt_version="v1")


def test_invalid_structured_output_raises_not_silently_accepted():
    """An invalid/unparseable LLM response must never silently proceed as if it were valid."""
    provider = _ReturnsGarbageProvider()
    with pytest.raises(LLMInvalidResponseError):
        provider.generate_structured("sys", "user", _DummySchema, prompt_version="v1", max_attempts=1)


def test_valid_structured_output_parses():
    provider = _ReturnsValidProvider()
    result, record = provider.generate_structured("sys", "user", _DummySchema, prompt_version="v1")
    assert result.value == "ok"
    assert record.provider == "dummy"
    assert record.prompt_version == "v1"
