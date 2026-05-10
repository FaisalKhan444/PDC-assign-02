import pytest
import time
import httpx
import respx
import threading
from fastapi.testclient import TestClient
from main import app
from core.database import Base, engine, SessionLocal
from core.models import User
from core.circuit_breaker import breaker, State
from core.config import settings

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    breaker.state = State.CLOSED
    breaker.failures = 0
    breaker.last_failure_at = 0.0
    yield
    Base.metadata.drop_all(bind=engine)


def seed_user(clerk_id="clerk_001", email="test@test.com", is_premium=True):
    db = SessionLocal()
    user = User(clerk_id=clerk_id, email=email, is_premium=is_premium)
    db.add(user)
    db.commit()
    db.close()


def make_doc(title="Test", content="Hello"):
    r = client.post("/documents", json={"title": title, "content": content})
    assert r.status_code == 201
    return r.json()


def test_student_id_header():
    r = client.get("/health")
    assert r.headers["x-student-id"] == "BSAI23028"


def test_create_document():
    doc = make_doc()
    assert doc["version"] == 1
    assert doc["title"] == "Test"


def test_update_document_success():
    doc = make_doc()
    r = client.put(f"/documents/{doc['id']}", json={"content": "Updated", "version": 1})
    assert r.status_code == 200
    assert r.json()["version"] == 2


def test_optimistic_lock_conflict():
    doc = make_doc()
    client.put(f"/documents/{doc['id']}", json={"content": "User A", "version": 1})
    r = client.put(f"/documents/{doc['id']}", json={"content": "User B stale", "version": 1})
    assert r.status_code == 409
    assert r.json()["detail"]["server_version"] == 2


def test_concurrent_updates():
    doc = make_doc()
    results = []

    def update(content):
        r = client.put(f"/documents/{doc['id']}", json={"content": content, "version": 1})
        results.append(r.status_code)

    t1 = threading.Thread(target=update, args=("Thread A",))
    t2 = threading.Thread(target=update, args=("Thread B",))
    t1.start(); t2.start()
    t1.join(); t2.join()

    assert all(s in (200, 409) for s in results)
    final = client.get(f"/documents/{doc['id']}")
    assert final.json()["version"] >= 2


def test_webhook_processes_cancellation():
    seed_user()
    r = client.post("/webhooks/clerk", json={
        "event_type": "subscription.cancelled",
        "clerk_id": "clerk_001",
        "idempotency_key": "evt_001",
    })
    assert r.status_code == 200
    assert r.json()["is_premium"] is False


def test_webhook_idempotent():
    seed_user()
    payload = {"event_type": "subscription.cancelled", "clerk_id": "clerk_001", "idempotency_key": "evt_dup"}
    client.post("/webhooks/clerk", json=payload)
    r = client.post("/webhooks/clerk", json=payload)
    assert r.json()["status"] == "already_processed"


@respx.mock
def test_llm_success():
    respx.post(settings.LLM_API_URL).mock(return_value=httpx.Response(
        200, json={"choices": [{"message": {"content": "Hello!"}}]}
    ))
    r = client.post("/llm/ask", json={"prompt": "hi"})
    assert r.json()["source"] == "llm"
    assert r.json()["circuit_state"] == "closed"


@respx.mock
def test_circuit_opens_on_failures():
    respx.post(settings.LLM_API_URL).mock(side_effect=httpx.ConnectError("down"))
    for _ in range(settings.CB_FAILURE_THRESHOLD):
        client.post("/llm/ask", json={"prompt": "hi"})
    assert breaker.state == State.OPEN


def test_circuit_open_returns_fallback():
    breaker.state = State.OPEN
    breaker.last_failure_at = time.time() + 9999
    r = client.post("/llm/ask", json={"prompt": "hi"})
    assert r.json()["source"] == "fallback"
    assert r.json()["circuit_state"] == "open"
