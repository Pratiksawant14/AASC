from sqlalchemy.orm import Session

from db.models import AuditLogEntry


def log_event(
    db: Session,
    exception_id: str,
    actor: str,
    event_type: str,
    title: str,
    description: str | None = None,
    previous_status: str | None = None,
    new_status: str | None = None,
    model_identifier: str | None = None,
    prompt_version: str | None = None,
    meta: dict | None = None,
) -> AuditLogEntry:
    entry = AuditLogEntry(
        exception_id=exception_id,
        actor=actor,
        event_type=event_type,
        title=title,
        description=description,
        previous_status=previous_status,
        new_status=new_status,
        model_identifier=model_identifier,
        prompt_version=prompt_version,
        metadata_json=meta or {},
    )
    db.add(entry)
    db.commit()
    return entry
