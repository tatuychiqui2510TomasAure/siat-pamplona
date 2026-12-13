"""Asistente: validación y herramientas, sin llamar a Gemini (no gasta cuota ni necesita internet)."""
import json

from fastapi.testclient import TestClient

from app.backend import asistente
from app.backend.main import app

cliente = TestClient(app)


def test_sin_llave_responde_503(monkeypatch):
    asistente._agente_base.cache_clear()
    monkeypatch.setattr(asistente, "_env", lambda nombre, defecto=None: defecto)
    r = cliente.post("/api/asistente", json={"pregunta": "hola"})
    assert r.status_code == 503 and "GOOGLE_API_KEY" in r.json()["detail"]
    asistente._agente_base.cache_clear()


def test_pregunta_vacia_se_rechaza():
    assert cliente.post("/api/asistente", json={"pregunta": ""}).status_code == 422


def test_herramientas_leen_datos_reales():
    h = {t.name: t for t in asistente._herramientas()}
    ranking = json.loads(h["ranking_unidades"].invoke({"clase": "Todas", "cuantas": 3}))
    assert len(ranking) == 3 and ranking[0]["prob_alta"] >= ranking[-1]["prob_alta"]
    ficha = json.loads(h["ficha_unidad"].invoke({"codigo": ranking[0]["codigo"] or "1"}))
    assert ficha["clase_predicha"] in ("Baja", "Media", "Alta")
    assert "No existe" in h["ficha_unidad"].invoke({"codigo": "U9999"})
    assert "melton" in h["diccionario_variables"].invoke({"variable": "melton"}).lower()
