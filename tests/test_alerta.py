"""Alerta por lluvia: parámetros, simulación y monitoreo (Open-Meteo simulado, sin internet)."""
import datetime as dt

import pytest
from fastapi.testclient import TestClient

from app.backend import monitoreo
from app.backend.main import app
from src.modelo import alerta_lluvia

cliente = TestClient(app)


def test_parametros_limitan_la_lluvia_al_maximo_registrado():
    p = cliente.get("/api/alerta/parametros").json()
    r24 = p["rangos"]["lluvia_24h_mm"]
    assert r24["maximo_registrado"] <= r24["max"] < 100  # nada de 386 mm
    assert p["umbrales"]["Amarillo"] < p["umbrales"]["Naranja"] < p["umbrales"]["Rojo"]
    assert set(p["matriz"]) == {"Baja", "Media", "Alta"}


def test_mas_lluvia_nunca_baja_el_nivel():
    niveles = []
    for mm in (0, 10, 30, 60):
        r = cliente.post("/api/alerta/simular", json={"lluvia_24h_mm": mm, "lluvia_30d_mm": mm * 4,
                                                       "fecha": "2026-04-15"}).json()
        niveles.append(alerta_lluvia.NIVELES.index(r["lluvia"]["nivel"]))
    assert niveles == sorted(niveles)
    assert niveles[0] == 0 and niveles[-1] >= 2


def test_lluvia_fuera_de_rango_se_rechaza():
    r = cliente.post("/api/alerta/simular", json={"lluvia_24h_mm": 386, "lluvia_30d_mm": 400})
    assert r.status_code == 422


def test_alerta_final_combina_susceptibilidad_y_lluvia():
    r = cliente.post("/api/alerta/simular", json={"lluvia_24h_mm": 0, "lluvia_30d_mm": 10,
                                                   "clase_susceptibilidad": "Alta"}).json()
    assert r["alerta_final"] == alerta_lluvia.alerta_final("Alta", r["lluvia"]["nivel"])


def test_monitoreo_sin_internet(monkeypatch):
    hoy = dt.date.today()
    fechas = [(hoy + dt.timedelta(days=d)).isoformat() for d in range(-30, 8)]

    def falso(puntos):
        return [{"daily": {"time": fechas, "precipitation_sum": [2.0] * len(fechas)}} for _ in puntos]

    monkeypatch.setattr(monitoreo, "_consultar_open_meteo", falso)
    r = cliente.get("/api/alerta/monitoreo?forzar=true")
    assert r.status_code == 200
    d = r.json()
    assert len(d["unidades"]) == sum(d["conteo_alerta_hoy"].values()) > 0
    u = d["unidades"][0]
    assert len(u["pronostico"]) == 8 and u["pronostico"][0]["fecha"] == hoy.isoformat()
    assert u["lluvia_30d_mm"] == pytest.approx(60.0)
