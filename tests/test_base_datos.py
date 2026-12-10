"""El modo real lee de PostgreSQL + PostGIS si hay base, y si no, del archivo exportado."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


def _modo_real(url):
    """Carga datos_reales en un proceso aparte con SIAT_DB_URL dada y devuelve un resumen."""
    codigo = (
        "import json; from app.backend import datos_reales as r; "
        "print(json.dumps({'fuente': r.FUENTE, 'unidades': len(r.UNIDADES), 'eventos': len(r.EVENTOS), "
        "'modelos': len(r.MODELOS_BASE), 'usuarios': len(r.USUARIOS), "
        "'u541': [u['clase'] for u in r.UNIDADES if u['id'] == 541]}))"
    )
    entorno = {**os.environ, "SIAT_MODO_DEMO": "0", "SIAT_DB_URL": url}
    salida = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=entorno, capture_output=True,
                            text=True, timeout=300, check=True).stdout
    return json.loads(salida.strip().splitlines()[-1])


def test_sin_base_usa_el_archivo():
    r = _modo_real("postgresql://nadie:nada@localhost:1/no_existe")
    assert r["fuente"] == "archivo"
    assert r["unidades"] == 160 and r["u541"] == ["Alta"]


def test_con_base_lee_de_postgis():
    from app.backend.base_datos import url_base
    url = url_base()
    if not url:
        pytest.skip("No hay SIAT_DB_URL (base de datos no configurada)")
    r = _modo_real(url)
    if r["fuente"] != "base de datos":
        pytest.skip("La base de datos configurada no responde")
    assert r == {"fuente": "base de datos", "unidades": 160, "eventos": 96, "modelos": 3, "usuarios": 3,
                 "u541": ["Alta"]}
