"""Approval/execution status transition tests. Covers Scenario G (rejection) and governance rules:
an AI agent must never be able to bypass the approval gate by jumping straight to Executed/Simulated."""
import pytest

from db.models import ExceptionStatus as S
from services.status_machine import validate_transition, InvalidStatusTransitionError


def test_valid_forward_path():
    validate_transition(S.DRAFT.value, S.ANALYSIS_IN_PROGRESS.value)
    validate_transition(S.ANALYSIS_IN_PROGRESS.value, S.PENDING_APPROVAL.value)
    validate_transition(S.PENDING_APPROVAL.value, S.APPROVED.value)
    validate_transition(S.APPROVED.value, S.EXECUTION_PREPARED.value)
    validate_transition(S.EXECUTION_PREPARED.value, S.SIMULATED.value)


def test_scenario_g_rejection_path():
    validate_transition(S.PENDING_APPROVAL.value, S.REJECTED.value)


def test_cannot_skip_approval_gate():
    """An agent must never be able to jump straight from Draft/Analysis to Simulated/Executed,
    bypassing the human approval step."""
    with pytest.raises(InvalidStatusTransitionError):
        validate_transition(S.DRAFT.value, S.SIMULATED.value)
    with pytest.raises(InvalidStatusTransitionError):
        validate_transition(S.ANALYSIS_IN_PROGRESS.value, S.EXECUTED.value)
    with pytest.raises(InvalidStatusTransitionError):
        validate_transition(S.PENDING_APPROVAL.value, S.EXECUTED.value)


def test_terminal_states_have_no_forward_transitions_except_documented_retry():
    with pytest.raises(InvalidStatusTransitionError):
        validate_transition(S.EXECUTED.value, S.DRAFT.value)
    with pytest.raises(InvalidStatusTransitionError):
        validate_transition(S.CANCELLED.value, S.ANALYSIS_IN_PROGRESS.value)


def test_same_state_is_a_noop():
    validate_transition(S.DRAFT.value, S.DRAFT.value)
