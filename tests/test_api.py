from fastapi.testclient import TestClient

from app.backend.main import app


def test_salud():
    assert TestClient(app).get("/salud").json() == {"estado": "ok"}
