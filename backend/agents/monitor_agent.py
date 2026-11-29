import json

from db.models import Exception_
from llm.base import LLMCallRecord
from llm.factory import get_llm_provider
from schemas.agent_io import ExceptionClassification
from agents.prompts import monitor_agent_prompt


def run(exc: Exception_) -> tuple[ExceptionClassification, LLMCallRecord]:
    """Monitor / Exception Analysis Agent: classify the exception as given. Never invents fields."""
    exception_payload = {
        "id": exc.id,
        "title": exc.title,
        "type": exc.type,
        "supplier_id": exc.supplier_id,
        "purchase_order_id": exc.purchase_order_id,
        "existing_severity": exc.severity,
        "priority": exc.priority,
        "delay_days": exc.delay_days,
        "reason": exc.reason,
        "description": exc.description,
    }
    user_prompt = (
        "Classify the following exception. Only use the fields given; list anything missing.\n\n"
        + json.dumps(exception_payload, default=str)
    )
    provider = get_llm_provider()
    result, record = provider.generate_structured(
        system_prompt=monitor_agent_prompt.SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ExceptionClassification,
        prompt_version=monitor_agent_prompt.VERSION,
    )
    return result, record
