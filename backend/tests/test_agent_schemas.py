"""Agent output schema validation. An invalid agent output must never silently pass through."""
import pytest
from pydantic import ValidationError

from schemas.agent_io import ExceptionClassification, ImpactNarrative, RecoveryExplanationBatch


def test_exception_classification_requires_confidence_in_range():
    with pytest.raises(ValidationError):
        ExceptionClassification(exception_type="Supplier Delay", severity="High", summary="x", confidence=1.5)


def test_exception_classification_valid():
    result = ExceptionClassification(exception_type="Supplier Delay", severity="High", summary="x", confidence=0.9)
    assert result.missing_information == []


def test_impact_narrative_missing_required_field_rejected():
    with pytest.raises(ValidationError):
        ImpactNarrative(risk_assessment="High", planner_attention_points=[], key_assumptions=[])


def test_recovery_explanation_batch_structure():
    batch = RecoveryExplanationBatch.model_validate({
        "explanations": [
            {"option_name": "Opt A", "recommendation_explanation": "x", "trade_off_summary": "y"}
        ]
    })
    assert len(batch.explanations) == 1
