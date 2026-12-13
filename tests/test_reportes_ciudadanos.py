"""Reportes ciudadanos: validación, permisos y regla de etiquetas del reentrenamiento.
El flujo completo contra la base (crear, aprobar) corre solo si hay PostgreSQL con la migración 002."""
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.backend.main import app
from src.modelo.reentrenar import dataset_con_reportes, siguiente_version

cliente = TestClient(app)


def test_fuera_de_rango_se_rechaza_sin_tocar_la_base():
    r = cliente.post("/api/reportes-ciudadanos", json={"tipo": "remocion", "fecha_evento": "2026-01-01",
                                                       "lat": 4.6, "lon": -74.1})
    assert r.status_code == 422


def test_revisar_y_reentrenar_piden_analista(h_consulta):
    assert cliente.get("/api/reportes-ciudadanos").status_code == 401
    assert cliente.post("/api/reportes-ciudadanos/1/aprobar").status_code == 401
    assert cliente.post("/api/reportes-ciudadanos/reentrenar").status_code == 401
    assert cliente.post("/api/reportes-ciudadanos/reentrenar", headers=h_consulta).status_code == 403


def test_un_reporte_aprobado_sube_la_etiqueta_con_la_regla_del_dataset():
    base = pd.read_csv("data/processed/dataset_v2.csv").set_index("id_unidad")
    baja = base.index[base["n_eventos"] == 0][0]
    media = base.index[base["n_eventos"] == 1][0]
    df = dataset_con_reportes({baja: 1, media: 1}).set_index("id_unidad")
    assert df.loc[baja, "etiqueta"] == "Media"
    assert df.loc[media, "etiqueta"] == "Alta"
    assert (df["n_eventos"].sum() - base["n_eventos"].sum()) == 2


def test_las_versiones_no_se_sobrescriben(tmp_path):
    assert siguiente_version(tmp_path) == "v2.1"
    (tmp_path / "modelo_v2.1.joblib").write_bytes(b"")
    (tmp_path / "modelo_v2.3.joblib").write_bytes(b"")
    assert siguiente_version(tmp_path) == "v2.4"


def test_ambee_solo_tipos_que_aplican():
    from app.backend import ambee
    ls = ambee.normalizar({"event_type": "LS", "lat": 7.38, "lng": -72.62, "date": "2026-12-01 10:00:00",
                           "event_id": "x1", "event_name": "Landslide"})
    assert ls["tipo"] == "remocion" and ls["id_externo"] == "x1"
    assert ambee.normalizar({"event_type": "EQ", "lat": 7.38, "lng": -72.62, "date": "2026-12-01"}) is None
    assert ambee.normalizar({"event_type": "FL", "lat": "sin dato", "lng": -72.62, "date": "2026-12-01"}) is None


def test_ambee_sin_llave_avisa(monkeypatch, h_analista):
    from app.backend import ambee
    monkeypatch.setattr(ambee, "llave", lambda: None)
    r = cliente.post("/api/reportes-ciudadanos/importar-ambee", headers=h_analista)
    assert r.status_code in (503,) and "AMBEE_API_KEY" in r.json()["detail"]
