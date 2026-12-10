"""Datos reales del modelo (modo real, SIAT_MODO_DEMO=0).

Tiene la misma interfaz que datos_demo.py, así que servicios.py y las rutas no
cambian: solo cambia de dónde salen los datos.

- Unidades, eventos, métricas, importancia y agrupamiento: models/api/datos_reales.json,
  que genera el Área 2 con `python -m src.modelo.exportar_api`.
- Simulación: el modelo final (models/modelo_final.joblib) con src/modelo/predecir.py.
- Lluvia: serie diaria real de la estación IDEAM ISER Pamplona (data/processed/serie_diaria.csv).
- Usuarios: los mismos de prueba de datos_demo (no hay base de datos todavía).
"""
import csv
import datetime as dt
import json
from functools import lru_cache
from pathlib import Path

from app.backend.datos_demo import USUARIOS  # noqa: F401  (mismas cuentas de prueba)

RAIZ = Path(__file__).resolve().parents[2]
ARCHIVO = RAIZ / "models" / "api" / "datos_reales.json"
MODELO = RAIZ / "models" / "modelo_final.joblib"
SERIE = RAIZ / "data" / "processed" / "serie_diaria.csv"

_datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))

CUENCA = _datos["cuenca"]
GEOMETRIA_ESQUEMATICA = False

# Unidades con las mismas llaves que datos_demo.UNIDADES, más las propias del modelo real
# (codigo, shap, atributos_modelo, precip_max_diaria_mm, cobertura_boscosa_pct...).
UNIDADES = [dict(u, prob=tuple(u["prob"])) for u in _datos["unidades"]]
_POR_ID = {u["id"]: u for u in UNIDADES}

# Todas las unidades tienen la misma lluvia máxima diaria (estación ISER Pamplona).
PRECIP_MAX_DIARIA_MM = UNIDADES[0]["precip_max_diaria_mm"]


def cobertura_boscosa_pct(u):
    return u["cobertura_boscosa_pct"]


def poligono_geojson(id_unidad):
    return _POR_ID[id_unidad]["geometria"]


EVENTOS = _datos["eventos"]

# Etiquetas para SHAP e importancia: nombres del modelo y nombres de la API.
ETIQUETAS_VARIABLES = {
    **_datos["etiquetas_variables"],
    "pendiente_media": "Pendiente media", "razon_relieve": "Razón de relieve", "gravelius": "Gravelius (Kc)",
    "tc_kirpich_min": "Tiempo de concentración", "coef_torrencialidad": "Coef. torrencialidad",
    "long_cauce_km": "Long. cauce principal", "precip_max_diaria_mm": "Precip. máx. diaria",
    "cobertura_boscosa_pct": "Cobertura boscosa", "dist_remocion_m": "Dist. a remoción en masa",
}

IMPORTANCIA = [(i["variable"], i["peso_manual"], i["shap_medio_normalizado"]) for i in _datos["importancia"]]

MODELOS_BASE = [{k: v for k, v in m.items() if k != "activo"} for m in _datos["modelos"]]
MODELO_ACTIVO_INICIAL = next(m["id"] for m in _datos["modelos"] if m["activo"])

CLUSTERS = _datos["clusters"]

ESTACION = dict(codigo="16015020", nombre="ISER Pamplona [16015020]", fuente="IDEAM (DHIME)")


# ---------------------------------------------------------------- simulación con el modelo final
# Nombre del atributo en la API -> columna del modelo (docs/CONTRATOS.md)
_API_A_MODELO = {
    "pendiente_media": "pendiente_media_pct",
    "melton": "melton",
    "densidad_drenaje": "densidad_drenaje",
    "precip_max_diaria_mm": "lluvia_max_24h_mm",
    "cobertura_boscosa_pct": "pct_bosque",
}


@lru_cache(maxsize=1)
def _modelo():
    from src.modelo.predecir import cargar_modelo
    return cargar_modelo(MODELO)


def _atributos_tipicos() -> dict:
    """Unidad de referencia para simular una unidad nueva: mediana (o valor más frecuente)."""
    filas = [u["atributos_modelo"] for u in UNIDADES]
    tipicos = {}
    for k in filas[0]:
        valores = [f[k] for f in filas]
        if isinstance(valores[0], str):
            tipicos[k] = max(set(valores), key=valores.count)
        else:
            tipicos[k] = sorted(valores)[len(valores) // 2]
    return tipicos


def predecir_escenario(atributos_api: dict, id_unidad: int | None = None) -> dict:
    """Probabilidades del modelo final con los atributos de la API cambiados."""
    from src.modelo.predecir import predecir
    base = dict(_POR_ID[id_unidad]["atributos_modelo"]) if id_unidad is not None else _atributos_tipicos()
    for api, columna in _API_A_MODELO.items():
        if api in atributos_api and atributos_api[api] is not None:
            base[columna] = atributos_api[api]
    return predecir(_modelo(), [base])[0]["probabilidades"]


# ---------------------------------------------------------------- lluvia real
@lru_cache(maxsize=1)
def _serie() -> dict:
    with open(SERIE, encoding="utf-8") as f:
        return {fila["fecha"][:10]: float(fila["lluvia_iser_mm"]) for fila in csv.DictReader(f)}


def lluvia_diaria_mm(dia: dt.date) -> float | None:
    """Lluvia medida (o rellenada con NASA POWER) en la estación ISER Pamplona; None fuera de la serie."""
    return _serie().get(dia.isoformat())
