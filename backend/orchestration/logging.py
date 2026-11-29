from datetime import datetime, UTC

from sqlalchemy.orm import Session

from db.models import AgentExecutionLog, AgentExecutionStatus
from schemas.state import AgentRecord


def record(
    agent_name: str,
    order: int,
    status: AgentExecutionStatus,
    input_summary: str,
    output_summary: str = "",
    prompt_version: str | None = None,
    provider: str | None = None,
    model: str | None = None,
    duration_ms: int | None = None,
    validation_result: str | None = None,
    error: str | None = None,
) -> AgentRecord:
    return AgentRecord(
        agent_name=agent_name,
        execution_order=order,
        status=status.value,
        input_summary=input_summary[:500],
        output_summary=(output_summary or "")[:500],
        prompt_version=prompt_version,
        llm_provider=provider,
        llm_model=model,
        duration_ms=duration_ms,
        validation_result=validation_result,
        error_details=error,
    )


def persist(db: Session, exception_id: str, rec: AgentRecord) -> None:
    db.add(AgentExecutionLog(
        exception_id=exception_id,
        agent_name=rec["agent_name"],
        execution_order=rec["execution_order"],
        input_summary=rec.get("input_summary"),
        output_summary=rec.get("output_summary"),
        prompt_version=rec.get("prompt_version"),
        llm_provider=rec.get("llm_provider"),
        llm_model=rec.get("llm_model"),
        status=rec["status"],
        duration_ms=rec.get("duration_ms"),
        validation_result=rec.get("validation_result"),
        error_details=rec.get("error_details"),
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
    ))
    db.commit()
