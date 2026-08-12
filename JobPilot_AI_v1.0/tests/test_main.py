from fastapi.testclient import TestClient

from app.main import app


def test_status_endpoint():
    response = TestClient(app).get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert "daily_limit" in data
    assert "applications_today" in data
    assert "manual_actions_pending" in data
