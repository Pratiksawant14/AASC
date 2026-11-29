"""API-level integration tests using FastAPI's TestClient against an isolated in-memory SQLite
database (dependency-injected), with a stub authenticated user (JWT layer is covered directly by
exercising security.py below). The LangGraph /analyze-impact and /recovery-options endpoints make
real LLM calls by design and were verified manually end-to-end against live OpenRouter/Gemini
providers (see PROJECT_KNOWLEDGE.md) — they are intentionally not re-mocked here, since mocking
every agent's LLM call would mostly test the mocks rather than the wiring. This suite instead
covers everything that does NOT require an LLM call: validation, governance, audit, auth hashing.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from db.base import Base
from db import models
from db.session import get_db
from deps import get_current_user
from security import hash_password, verify_password, create_access_token, decode_access_token
import main


@pytest.fixture()
def client():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    user = models.User(id="USR-TEST", email="test@aasc.com", name="Test Planner",
                        role="Supply Chain Planner", password_hash=hash_password("password"))
    supplier = models.Supplier(id="SUP-T", name="Test Supplier", region="EU", status="Active",
                                 lead_time_days=5, reliability_score=90.0)
    material = models.Material(id="MAT-T", sku="MAT-T", name="Test Part")
    po = models.PurchaseOrder(id="PO-T", supplier_id="SUP-T", material_id="MAT-T", quantity=100, total_amount=1000)
    session.add_all([user, supplier, material, po])
    session.commit()

    def _get_db_override():
        yield session

    def _get_current_user_override():
        return user

    main.app.dependency_overrides[get_db] = _get_db_override
    main.app.dependency_overrides[get_current_user] = _get_current_user_override

    with TestClient(main.app) as c:
        yield c, session

    main.app.dependency_overrides.clear()
    session.close()
    engine.dispose()


def test_password_hash_roundtrip():
    hashed = hash_password("my-secret")
    assert verify_password("my-secret", hashed)
    assert not verify_password("wrong", hashed)


def test_jwt_roundtrip():
    token = create_access_token("USR-1", "a@b.com", "Planner")
    payload = decode_access_token(token)
    assert payload["sub"] == "USR-1"
    assert payload["email"] == "a@b.com"


def test_create_exception_requires_existing_supplier(client):
    c, _ = client
    resp = c.post("/api/exceptions/supplier-delay", json={
        "title": "x", "supplier_id": "SUP-NONEXISTENT", "purchase_order_id": "PO-T",
        "delay_days": 3, "severity": "High", "priority": "P1", "reason": "test",
    })
    assert resp.status_code == 404


def test_create_exception_requires_existing_po(client):
    c, _ = client
    resp = c.post("/api/exceptions/supplier-delay", json={
        "title": "x", "supplier_id": "SUP-T", "purchase_order_id": "PO-NONEXISTENT",
        "delay_days": 3, "severity": "High", "priority": "P1", "reason": "test",
    })
    assert resp.status_code == 404


def test_create_and_list_exception(client):
    c, _ = client
    create_resp = c.post("/api/exceptions/supplier-delay", json={
        "title": "Delayed widget", "supplier_id": "SUP-T", "purchase_order_id": "PO-T",
        "delay_days": 5, "severity": "High", "priority": "P1", "reason": "test delay",
    })
    assert create_resp.status_code == 200
    exc_id = create_resp.json()["id"]
    assert create_resp.json()["status"] == "Draft"

    list_resp = c.get("/api/exceptions/")
    assert list_resp.status_code == 200
    assert any(e["id"] == exc_id for e in list_resp.json())

    audit_resp = c.get(f"/api/exceptions/{exc_id}/audit-history")
    assert audit_resp.status_code == 200
    assert any(e["event_type"] == "exception_created" for e in audit_resp.json())


def test_context_endpoint_returns_real_linked_data(client):
    c, _ = client
    create_resp = c.post("/api/exceptions/supplier-delay", json={
        "title": "x", "supplier_id": "SUP-T", "purchase_order_id": "PO-T",
        "delay_days": 2, "severity": "Medium", "priority": "P2", "reason": "test",
    })
    exc_id = create_resp.json()["id"]
    ctx_resp = c.get(f"/api/exceptions/{exc_id}/context")
    assert ctx_resp.status_code == 200
    body = ctx_resp.json()
    assert body["supplier"]["id"] == "SUP-T"
    assert body["purchase_order"]["id"] == "PO-T"


def test_approve_recovery_rejects_when_no_options_exist_yet(client):
    """Governance: approval must reference a real, persisted recovery option — it cannot be
    approved before the pipeline has produced one."""
    c, _ = client
    create_resp = c.post("/api/exceptions/supplier-delay", json={
        "title": "x", "supplier_id": "SUP-T", "purchase_order_id": "PO-T",
        "delay_days": 2, "severity": "Medium", "priority": "P2", "reason": "test",
    })
    exc_id = create_resp.json()["id"]
    resp = c.post(f"/api/exceptions/{exc_id}/approve-recovery", json={"option_id": "OPT-FAKE"})
    assert resp.status_code in (404, 409)


def test_scenario_h_approval_cannot_execute_from_draft(client):
    """Scenario H: an exception still in Draft (never analyzed) cannot be approved — the status
    machine must block it rather than silently marking it executed."""
    c, _ = client
    create_resp = c.post("/api/exceptions/supplier-delay", json={
        "title": "x", "supplier_id": "SUP-T", "purchase_order_id": "PO-T",
        "delay_days": 2, "severity": "Medium", "priority": "P2", "reason": "test",
    })
    exc_id = create_resp.json()["id"]
    resp = c.post(f"/api/exceptions/{exc_id}/approve-recovery", json={"option_id": "OPT-ANY"})
    assert resp.status_code != 200


def test_impact_analysis_404_before_any_run(client):
    c, _ = client
    create_resp = c.post("/api/exceptions/supplier-delay", json={
        "title": "x", "supplier_id": "SUP-T", "purchase_order_id": "PO-T",
        "delay_days": 2, "severity": "Medium", "priority": "P2", "reason": "test",
    })
    exc_id = create_resp.json()["id"]
    resp = c.get(f"/api/exceptions/{exc_id}/impact-analysis")
    assert resp.status_code == 404


def test_unknown_exception_returns_404(client):
    c, _ = client
    resp = c.get("/api/exceptions/EXC-DOES-NOT-EXIST")
    assert resp.status_code == 404
