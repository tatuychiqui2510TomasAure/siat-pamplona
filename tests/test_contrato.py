"""Pruebas del contrato de la API: que existan las rutas de la Tabla 5 y quién puede usarlas.

Las consultas son públicas; solo entrenar, activar modelos y cargar datos piden sesión de analista."""
import pytest

from app.backend.main import app

# Tabla 5 del informe (sección 2.4): (método, ruta, quién puede usarla)
TABLA_5 = [
    ("post", "/api/auth/login", "publica"),
    ("post", "/api/datos/carga", "analista"),
    ("get", "/api/datos/carga/{id_carga}", "analista"),
    ("get", "/api/unidades", "publica"),
    ("get", "/api/unidades/{id_unidad}", "publica"),
    ("post", "/api/modelos/entrenar", "analista"),
    ("get", "/api/modelos", "publica"),
    ("put", "/api/modelos/{id_modelo}/activar", "analista"),
    ("post", "/api/prediccion/simular", "publica"),
    ("get", "/api/clusters", "publica"),
    ("get", "/api/reportes/{tipo}", "publica"),
]
# Rutas que el frontend necesita y la Tabla 5 no trae
EXTRAS = [
    ("get", "/api/eventos", "publica"),
    ("get", "/api/modelos/{id_modelo}/importancia", "publica"),
    ("get", "/api/estaciones/{codigo}/precipitacion", "publica"),
]
RUTAS = TABLA_5 + EXTRAS
_EJEMPLOS = {"id_carga": 1, "id_unidad": 2, "id_modelo": 3, "tipo": "csv", "codigo": "16015020"}


def _url(ruta):
    for nombre, valor in _EJEMPLOS.items():
        ruta = ruta.replace("{" + nombre + "}", str(valor))
    return ruta


def test_todas_las_rutas_de_la_tabla_5_existen():
    publicadas = app.openapi()["paths"]
    for metodo, ruta, _ in RUTAS:
        assert metodo in publicadas.get(ruta, {}), f"Falta {metodo.upper()} {ruta}"


@pytest.mark.parametrize("metodo,ruta,acceso", [r for r in RUTAS if r[2] != "publica"])
def test_sin_token_responde_401(cliente, metodo, ruta, acceso):
    r = getattr(cliente, metodo)(_url(ruta))
    assert r.status_code == 401


@pytest.mark.parametrize("metodo,ruta,acceso", [r for r in RUTAS if r[2] == "analista"])
def test_rutas_de_analista_rechazan_consulta_y_admin(cliente, h_consulta, h_admin, metodo, ruta, acceso):
    for cabecera in (h_consulta, h_admin):
        r = getattr(cliente, metodo)(_url(ruta), headers=cabecera)
        assert r.status_code == 403


@pytest.mark.parametrize("metodo,ruta,acceso", [r for r in RUTAS if r[2] == "publica" and r[1] != "/api/auth/login"])
def test_rutas_de_consulta_son_publicas(cliente, metodo, ruta, acceso):
    if metodo == "post":
        r = cliente.post(_url(ruta), json={"id_unidad": 2, "atributos": {}})
    else:
        r = cliente.get(_url(ruta))
    assert r.status_code not in (401, 403)


def test_respuestas_llevan_marca_de_datos_demo(cliente):
    assert cliente.get("/salud").headers["X-Datos-Demo"] == "true"


def test_cors_permite_el_frontend_de_desarrollo(cliente):
    r = cliente.options(
        "/api/unidades",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET",
                 "Access-Control-Request-Headers": "authorization"},
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
