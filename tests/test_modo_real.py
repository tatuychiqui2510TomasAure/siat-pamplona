"""La API en modo real (SIAT_MODO_DEMO=0) con los datos y el modelo del Área 2.

servicios.py elige el módulo de datos al importarse, así que el modo real se
prueba en un proceso aparte.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]

SCRIPT = r'''
import json
from fastapi.testclient import TestClient
from app.backend.main import app

c = TestClient(app)
tok = c.post("/api/auth/login", json={"correo": "analista@siat.local", "clave": "analista123"}).json()["access_token"]
h = {"Authorization": f"Bearer {tok}"}
r = {}
u = c.get("/api/unidades", headers=h)
r["unidades"] = [u.status_code, len(u.json()["features"]), u.json()["meta"]]
f = c.get("/api/unidades/541", headers=h)
r["ficha"] = [f.status_code, f.json()["nombre"], f.json()["prediccion"]["clase_predicha"],
              len(f.json()["shap"]["contribuciones"]), len(f.json()["eventos"])]
r["eventos"] = len(c.get("/api/eventos", headers=h).json()["features"])
s = c.post("/api/prediccion/simular", json={"id_unidad": 541, "atributos": {"cobertura_boscosa_pct": 90}}, headers=h)
r["simular"] = [s.status_code, sorted(s.json()["escenario"]["probabilidades"])]
n = c.post("/api/prediccion/simular", json={"atributos": {"pendiente_media": 60, "melton": 0.9,
           "densidad_drenaje": 2.5, "precip_max_diaria_mm": 48.4, "cobertura_boscosa_pct": 20}}, headers=h)
r["simular_nueva"] = n.status_code
k = c.get("/api/clusters", headers=h).json()
r["clusters"] = [k["k"], len(k["unidades"])]
m = c.get("/api/modelos", headers=h).json()
r["modelos"] = [(x["algoritmo"], x["activo"]) for x in m]
imp = c.get(f"/api/modelos/{[x for x in m if x['activo']][0]['id']}/importancia", headers=h)
r["importancia"] = imp.status_code
ll = c.get("/api/estaciones/16015020/precipitacion",
           params={"desde": "2011-04-01", "hasta": "2011-04-30", "agregacion": "mensual"}, headers=h)
r["lluvia"] = [ll.status_code, ll.json().get("resumen")]
print(json.dumps(r))
'''


@pytest.mark.skipif(not (RAIZ / "models/api/datos_reales.json").exists(), reason="falta exportar_api")
def test_api_en_modo_real():
    env = {**os.environ, "SIAT_MODO_DEMO": "0", "PYTHONIOENCODING": "utf-8"}
    salida = subprocess.run([sys.executable, "-c", SCRIPT], cwd=RAIZ, env=env, capture_output=True, text=True,
                            encoding="utf-8", timeout=300)
    assert salida.returncode == 0, salida.stderr[-2000:]
    r = json.loads(salida.stdout.strip().splitlines()[-1])
    assert r["unidades"][0] == 200 and r["unidades"][1] == 160
    assert r["unidades"][2]["geometria_esquematica"] is False
    assert r["ficha"][0] == 200 and "La Piñuela" in r["ficha"][1]
    assert r["ficha"][3] == 8 and r["ficha"][4] >= 1
    assert r["eventos"] > 50
    assert r["simular"] == [200, ["Alta", "Baja", "Media"]]
    assert r["simular_nueva"] == 200
    assert r["clusters"] == [2, 160]
    assert ("random_forest", True) in [tuple(x) for x in r["modelos"]]
    assert r["importancia"] == 200
    assert r["lluvia"][0] == 200 and r["lluvia"][1]["total_mm"] > 300  # abril de 2011: ~400 mm
