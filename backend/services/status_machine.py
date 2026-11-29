from db.models import ExceptionStatus as S

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    S.DRAFT.value: {S.ANALYSIS_IN_PROGRESS.value, S.CANCELLED.value},
    S.ANALYSIS_IN_PROGRESS.value: {S.RECOMMENDATION_READY.value, S.PENDING_APPROVAL.value, S.FAILED.value, S.CANCELLED.value},
    S.RECOMMENDATION_READY.value: {S.PENDING_APPROVAL.value, S.CANCELLED.value},
    S.PENDING_APPROVAL.value: {S.APPROVED.value, S.REJECTED.value, S.CANCELLED.value},
    S.APPROVED.value: {S.EXECUTION_PREPARED.value, S.CANCELLED.value},
    S.EXECUTION_PREPARED.value: {S.SIMULATED.value, S.FAILED.value},
    S.SIMULATED.value: {S.EXECUTED.value, S.FAILED.value},
    S.REJECTED.value: {S.ANALYSIS_IN_PROGRESS.value},
    S.FAILED.value: {S.ANALYSIS_IN_PROGRESS.value},
    S.EXECUTED.value: set(),
    S.CANCELLED.value: set(),
}


class InvalidStatusTransitionError(Exception):
    pass


def validate_transition(current: str, new: str) -> None:
    if new == current:
        return
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if new not in allowed:
        raise InvalidStatusTransitionError(
            f"Cannot transition exception status from '{current}' to '{new}'. "
            f"Allowed next states: {sorted(allowed) or 'none (terminal state)'}."
        )
