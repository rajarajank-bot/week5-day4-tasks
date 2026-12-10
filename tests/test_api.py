from app.main import app
from app.dependencies import get_llm_client
from app.config import get_settings

VALID_HEADERS = {"x-api-key": "user1_secret_key_123"}

def test_1_health_public(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

def test_2_auth_missing_key(client):
    res = client.post("/chat", json={"session_id": "session_1", "message": "Hi"})
    assert res.status_code == 401
    assert res.json()["error"] == "unauthorized"

def test_3_auth_invalid_key(client):
    res = client.post("/chat", headers={"x-api-key": "wrong_key"}, json={"session_id": "session_1", "message": "Hi"})
    assert res.status_code == 403
    assert res.json()["error"] == "forbidden"

def test_4_auth_valid_key_and_counter(client):
    res = client.post("/chat", headers=VALID_HEADERS, json={"session_id": "session_1", "message": "Hello"})
    assert res.status_code == 200
    assert res.json()["request_count"] >= 1

def test_5_validation_message_too_long(client):
    long_msg = "a" * 505
    res = client.post("/chat", headers=VALID_HEADERS, json={"session_id": "session_1", "message": long_msg})
    assert res.status_code == 413
    assert res.json()["error"] == "payload_too_large"

def test_6_chat_success_mocked_llm(client):
    res = client.post("/chat", headers=VALID_HEADERS, json={"session_id": "session_1", "message": "Test prompt"})
    assert res.status_code == 200
    assert res.json()["reply"] == "Mocked reply: Test prompt"
    assert res.json()["llm_instance_id"] == 999999

def test_7_session_not_found_404(client):
    res = client.get("/sessions/unknown", headers=VALID_HEADERS)
    assert res.status_code == 404
    data = res.json()
    assert data["error"] == "not_found"
    assert "request_id" in data

def test_8_upstream_llm_error_handler_502(client):
    res = client.post("/chat", headers=VALID_HEADERS, json={"session_id": "session_1", "message": "trigger_502"})
    assert res.status_code == 502
    assert res.json()["error"] == "bad_gateway"
    assert "request_id" in res.json()

def test_9_singleton_llm_client_and_session_success(client):
    app.dependency_overrides.pop(get_llm_client, None)
    s = get_settings()
    c1 = get_llm_client(s)
    c2 = get_llm_client(s)
    assert c1 is c2
    res = client.get("/sessions/session_1", headers=VALID_HEADERS)
    assert res.status_code == 200
    assert res.json()["session_id"] == "session_1"
