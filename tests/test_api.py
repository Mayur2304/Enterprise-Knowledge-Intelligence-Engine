import json

import pytest
from fastapi.testclient import TestClient

from ekie.api import create_app


@pytest.fixture(scope="module")
def client(engine):
    with TestClient(create_app(engine)) as c:
        yield c


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["index"]["chunks"] > 250 and body["models"]["generator"] == "extractive"


def test_query_requires_a_valid_token(client):
    assert client.post("/query", json={"question": "Which team owns search-api?"}).status_code == 401
    assert client.post("/query", json={"question": "Which team owns search-api?"}, headers={"Authorization": "Bearer nope"}).status_code == 401


def test_query_returns_answer_trace_and_log(client, engine):
    res = client.post("/query", json={"question": "Which team owns search-api?"}, headers={"Authorization": "Bearer demo-employee"})
    body = res.json()
    assert res.status_code == 200 and res.headers["X-Trace-Id"] == body["trace_id"]
    assert "OWN-search-api#full" in [p["chunk_id"] for p in body["passages"]]
    last = json.loads((engine.s.paths.logs / "traces.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert last["trace_id"] == body["trace_id"] and "question" not in last and last["timings_ms"]["total"] >= 0


def test_role_comes_from_the_token_not_the_body(client):
    question = {"question": "credential stuffing leaked passwords 48,000 accounts", "variant": "hybrid", "role": "security"}
    as_employee = client.post("/query", json=question, headers={"Authorization": "Bearer demo-employee"}).json()
    as_security = client.post("/query", json=question, headers={"Authorization": "Bearer demo-security"}).json()
    assert all(not p["chunk_id"].startswith("INC-2030") for p in as_employee["passages"])
    assert any(p["chunk_id"].startswith("INC-2030") for p in as_security["passages"])


def test_input_validation(client):
    headers = {"Authorization": "Bearer demo-employee"}
    assert client.post("/query", json={"question": "x" * 501}, headers=headers).status_code == 422
    assert client.post("/query", json={"question": "ok question", "variant": "magic"}, headers=headers).status_code == 422
