"""POST /api/auth/login y manejo del token."""
import datetime as dt

import jwt

from app.backend import config


def test_login_correcto_devuelve_token_y_rol(cliente):
    r = cliente.post("/api/auth/login", json={"correo": "analista@siat.local", "clave": "analista123"})
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["rol"] == "analista"
    assert cuerpo["token_type"] == "bearer"
    assert cuerpo["access_token"]


def test_login_acepta_el_correo_en_mayusculas(cliente):
    r = cliente.post("/api/auth/login", json={"correo": "Consulta@SIAT.local", "clave": "consulta123"})
    assert r.status_code == 200
    assert r.json()["rol"] == "consulta"


def test_login_con_clave_incorrecta_responde_401(cliente):
    r = cliente.post("/api/auth/login", json={"correo": "analista@siat.local", "clave": "otra"})
    assert r.status_code == 401
    assert "incorrectos" in r.json()["detail"]


def test_login_con_usuario_inexistente_responde_401(cliente):
    r = cliente.post("/api/auth/login", json={"correo": "nadie@siat.local", "clave": "x"})
    assert r.status_code == 401


def test_login_con_clave_muy_larga_responde_401_y_no_falla(cliente):
    r = cliente.post("/api/auth/login", json={"correo": "analista@siat.local", "clave": "a" * 200})
    assert r.status_code == 401


def test_login_sin_campos_responde_422(cliente):
    assert cliente.post("/api/auth/login", json={}).status_code == 422


def test_token_invalido_responde_401(cliente):
    r = cliente.get("/api/datos/carga/1", headers={"Authorization": "Bearer esto-no-es-un-token"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Token inválido"


def test_token_vencido_responde_401(cliente):
    vencido = jwt.encode(
        {"sub": "analista@siat.local", "nombre": "x", "rol": "analista",
         "exp": dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)},
        config.SECRET_KEY, algorithm=config.ALGORITMO_JWT,
    )
    r = cliente.get("/api/datos/carga/1", headers={"Authorization": f"Bearer {vencido}"})
    assert r.status_code == 401
    assert "expiró" in r.json()["detail"]


def test_token_firmado_con_otra_clave_responde_401(cliente):
    falso = jwt.encode(
        {"sub": "a@b.c", "nombre": "x", "rol": "analista",
         "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5)},
        "otra-clave-distinta-de-32-caracteres-o-mas", algorithm=config.ALGORITMO_JWT,
    )
    r = cliente.get("/api/datos/carga/1", headers={"Authorization": f"Bearer {falso}"})
    assert r.status_code == 401
