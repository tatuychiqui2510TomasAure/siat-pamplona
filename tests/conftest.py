"""Fixtures comunes de las pruebas de la API."""
import pytest
from fastapi.testclient import TestClient

from app.backend import servicios
from app.backend.main import app


@pytest.fixture(autouse=True)
def estado_limpio():
    """Cada prueba parte del estado de ejemplo inicial (modelos, cargas)."""
    servicios.reiniciar_estado()
    yield


@pytest.fixture
def cliente():
    return TestClient(app)


def _cabecera(cliente, correo, clave):
    r = cliente.post("/api/auth/login", json={"correo": correo, "clave": clave})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def h_analista(cliente):
    return _cabecera(cliente, "analista@siat.local", "analista123")


@pytest.fixture
def h_consulta(cliente):
    return _cabecera(cliente, "consulta@siat.local", "consulta123")


@pytest.fixture
def h_admin(cliente):
    return _cabecera(cliente, "admin@siat.local", "admin123")
