"""Datos reales del modelo (modo real, SIAT_MODO_DEMO=0).

Tiene la misma interfaz que datos_demo.py, así que servicios.py y las rutas no
cambian: solo cambia de dónde salen los datos.

- Si SIAT_DB_URL está definida (entorno o .env), unidades, eventos, modelos y usuarios
  salen de la base PostgreSQL + PostGIS (app/backend/base_datos.py). Si no está o la
  base no responde, salen de models/api/datos_reales.json (`python -m src.modelo.exportar_api`).
  FUENTE dice cuál se usó.
- Simulación: el modelo final (models/modelo_final.joblib) con src/modelo/predecir.py.
- Lluvia: serie diaria real de la estación IDEAM ISER Pamplona (data/processed/serie_diaria.csv).
"""
import csv
import datetime as dt
import json
from functools import lru_cache
from pathlib import Path

import logging

from app.backend import base_datos
from app.backend.datos_demo import USUARIOS as _USUARIOS_PRUEBA

RAIZ = Path(__file__).resolve().parents[2]
ARCHIVO = RAIZ / "models" / "api" / "datos_reales.json"
MODELO = RAIZ / "models" / "modelo_final.joblib"
SERIE = RAIZ / "data" / "processed" / "serie_diaria.csv"

_datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
FUENTE = "archivo"
_url = base_datos.url_base()
if _url:
    try:
        _datos = base_datos.leer(_url, _datos)
        FUENTE = "base de datos"
    except Exception as error:  # la API sigue funcionando con el archivo
        logging.getLogger("siat").warning("No se pudo leer la base de datos (%s); uso %s", error, ARCHIVO.name)

# Usuarios: los de la tabla usuario si hay base; si no, las cuentas de prueba de datos_demo
USUARIOS = _datos.get("usuarios") or _USUARIOS_PRUEBA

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
def _modelo_final():
    from src.modelo.predecir import cargar_modelo
    return cargar_modelo(MODELO)


# Modelo que usan el mapa y el simulador. Arranca con el modelo final; aplicar_modelo() lo cambia.
_activo = {"modelo": None}


def _modelo():
    return _activo["modelo"] or _modelo_final()


# Predicciones con las que arrancó la API (las del modelo final), para volver a ellas.
_ORIGINAL = {u["id"]: (u["clase"], u["prob"], u.get("shap")) for u in UNIDADES}
_IMPORTANCIA_ORIGINAL = list(IMPORTANCIA)
_cache_modelos: dict = {}


def _archivo_modelo(m: dict) -> Path | None:
    """Archivo .joblib de un modelo de la lista: el reentrenado guarda su ruta; los tres de la
    comparación v2 son el modelo final (Random Forest) y modelo_v2 (XGBoost)."""
    if m.get("ruta"):
        return RAIZ / m["ruta"]
    if m.get("version") == "v2-final" or m["algoritmo"] == "random_forest":
        return MODELO
    if m["algoritmo"] == "xgboost":
        return RAIZ / "models" / "modelo_v2.joblib"
    return None


def _cargar(m: dict):
    """Carga el modelo; si no tiene archivo (la regresión logística de la comparación) lo ajusta
    con dataset_v2 y pesos de clase, igual que en la validación."""
    if m["id"] in _cache_modelos:
        return _cache_modelos[m["id"]]
    import pandas as pd
    from src.modelo.entrenar import COLUMNA_ETIQUETA, _ajustar, codificar_etiquetas, variables_de
    from src.modelo.predecir import cargar_modelo

    ruta = _archivo_modelo(m)
    if ruta == MODELO:
        modelo = _modelo_final()
    elif ruta is not None and ruta.exists():
        modelo = cargar_modelo(ruta)
    else:
        df = pd.read_csv(RAIZ / "data" / "processed" / "dataset_v2.csv")
        numericas, categoricas = variables_de(df)
        modelo = _ajustar(m["algoritmo"], df[numericas + categoricas],
                          codificar_etiquetas(df[COLUMNA_ETIQUETA]), "pesos")
    _cache_modelos[m["id"]] = modelo
    return modelo


def aplicar_modelo(m: dict) -> int:
    """Recalcula clase, probabilidades, SHAP e importancia de todas las unidades con el modelo `m`.
    Lo llama servicios.activar_modelo; el mapa, la ficha y el simulador pasan a usar este modelo."""
    import pandas as pd
    from src.modelo.explicar import valores_shap
    from src.modelo.exportar_api import A_API, PESO_MANUAL_API
    from src.modelo.predecir import CLASES, predecir

    modelo = _cargar(m)
    if modelo is _modelo_final():
        restaurar()
        return len(UNIDADES)
    X = pd.DataFrame([u["atributos_modelo"] for u in UNIDADES])[modelo.variables_siat]
    pred = predecir(modelo, X)
    sv, variables = valores_shap(modelo, X)
    clases = list(getattr(modelo, "classes_", range(len(CLASES))))
    alta = clases.index(CLASES.index("Alta"))
    for i, (u, p) in enumerate(zip(UNIDADES, pred)):
        u["clase"] = p["clase"]
        u["prob"] = tuple(p["probabilidades"][c] for c in CLASES)
        u["shap"] = {v: round(float(sv[i, j, alta]), 4) for j, v in enumerate(variables)}
    imp = abs(sv).sum(axis=2).mean(axis=0)
    comparables = {v: float(imp[variables.index(v)]) for v in PESO_MANUAL_API}
    total = sum(comparables.values()) or 1
    manual = {a: w for a, w, _ in _IMPORTANCIA_ORIGINAL}
    IMPORTANCIA[:] = [(A_API[v], manual[A_API[v]], round(comparables[v] / total, 3)) for v in PESO_MANUAL_API]
    _activo["modelo"] = modelo
    return len(UNIDADES)


def restaurar() -> None:
    """Vuelve a las predicciones del modelo final (las de la base o del archivo exportado)."""
    for u in UNIDADES:
        u["clase"], u["prob"], shap = _ORIGINAL[u["id"]]
        if shap is not None:
            u["shap"] = shap
    IMPORTANCIA[:] = _IMPORTANCIA_ORIGINAL
    _activo["modelo"] = None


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
