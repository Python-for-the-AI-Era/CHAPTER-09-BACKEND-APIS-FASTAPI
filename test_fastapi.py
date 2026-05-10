import pytest
from httpx import AsyncClient, ASGITransport
from fastapi.testclient import TestClient

# ── Sync tests — simpler, works for most cases ───────────
client = TestClient(app)

def test_create_user():
    response = client.post("/users/", json={"email": "test@ex.com", "name": "Test"})
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@ex.com"

def test_validation_error():
    response = client.post("/users/", json={"email": "not-an-email"})
    assert response.status_code == 422

# ── Async tests with httpx ────────────────────────────────
@pytest.fixture
async def async_client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c

@pytest.fixture
def auth_headers(test_user):
    token = create_token(test_user.id, test_user.role)
    return {"Authorization": f"Bearer {token}"}

@pytest.mark.asyncio
async def test_create_alert(async_client, auth_headers, db_session):
    # Override DB to use test session
    app.dependency_overrides[get_db] = lambda: db_session
    response = await async_client.post("/alerts",
        json={"type": "sos", "location": [6.5, 3.4], "message": "help"},
        headers=auth_headers)
    assert response.status_code == 201
    app.dependency_overrides.clear()

# ── WebSocket test ────────────────────────────────────────
def test_websocket():
    with client.websocket_connect("/ws/42?token=test_token") as ws:
        ws.send_json({"type": "ping"})
        data = ws.receive_json()
        assert data["type"] == "pong"