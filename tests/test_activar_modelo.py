"""Activar otro modelo recalcula las predicciones del mapa (solo en modo real, que tiene los modelos)."""
from collections import Counter

import pytest

from app.backend import config, servicios

pytestmark = pytest.mark.skipif(config.MODO_DEMO, reason="el modo demo no tiene modelos entrenados")


def test_activar_xgboost_cambia_el_mapa_y_reiniciar_lo_devuelve():
    antes = Counter(f["properties"]["clase_predicha"] for f in servicios.coleccion_unidades()["features"])
    xgb = next(m for m in servicios.listar_modelos() if m["algoritmo"] == "xgboost")
    servicios.activar_modelo(xgb["id"])
    mapa = servicios.coleccion_unidades()
    despues = Counter(f["properties"]["clase_predicha"] for f in mapa["features"])
    assert mapa["meta"]["modelo_version"] == xgb["version"]
    assert despues != antes
    assert servicios.ficha_unidad(mapa["features"][0]["id"])["shap"]["contribuciones"]
    servicios.reiniciar_estado()
    assert Counter(f["properties"]["clase_predicha"] for f in servicios.coleccion_unidades()["features"]) == antes
