"""Módulo de alerta por lluvia (el "cuándo"), listo para usar desde la API.

El modelo de susceptibilidad (modelo_final, Random Forest) dice DÓNDE es más probable un evento,
pero no CUÁNDO: su variable de lluvia es la misma para las 160 unidades (estación ISER), así que
el bosque nunca la usa. El "cuándo" lo da la regresión logística de lluvia antecedente
(`models/alerta_lluvia.joblib`, ver src/modelo/temporal.py).

Este módulo:
- arma las variables de ese modelo a partir de una lista de lluvias diarias (30 días), venga
  de la estación, de Open-Meteo (modo Monitoreo) o de los controles del simulador;
- estima la humedad del suelo a partir de la lluvia (en tiempo real no tenemos la de NASA POWER),
  con una regresión ajustada sobre la misma serie histórica;
- traduce la probabilidad a un nivel (Verde, Amarillo, Naranja, Rojo) con umbrales sacados de la
  distribución histórica, porque la logística con pesos de clase no da probabilidades calibradas;
- combina nivel de lluvia y clase de susceptibilidad en una alerta final (matriz tipo SGC).

`python -m src.modelo.alerta_lluvia` recalcula `models/alerta_lluvia_meta.json` (umbrales,
rangos de los controles y coeficientes de humedad). La API solo lee ese JSON y el .joblib.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
MODELO = RAIZ / "models" / "alerta_lluvia.joblib"
META = RAIZ / "models" / "alerta_lluvia_meta.json"

VENTANAS = (1, 3, 7, 15, 30)
NIVELES = ["Verde", "Amarillo", "Naranja", "Rojo"]

# Alerta final = susceptibilidad (dónde) x nivel de lluvia (cuándo).
# Filas: clase de susceptibilidad; columnas: nivel de lluvia.
MATRIZ = {
    "Baja": ["Verde", "Verde", "Amarillo", "Naranja"],
    "Media": ["Verde", "Amarillo", "Naranja", "Rojo"],
    "Alta": ["Amarillo", "Naranja", "Rojo", "Rojo"],
}


# ------------------------------------------------------------------ cálculo de la meta (offline)

def _rasgos_humedad(r):
    """Variables para estimar la humedad del suelo a partir de la lluvia."""
    return np.column_stack([r["lluvia_7d"], r["lluvia_30d"], np.log1p(r["lluvia_30d"]),
                            r["estacion_sin"], r["estacion_cos"]])


def calcular_meta() -> dict:
    """Umbrales, rangos y regresión de humedad a partir de data/processed/serie_diaria.csv."""
    import joblib
    from sklearn.linear_model import LinearRegression

    from src.modelo.temporal import cargar_serie, rasgos_base

    df = cargar_serie()
    r = rasgos_base(df)
    modelo = joblib.load(MODELO)

    humedad = {}
    for col in ("humedad_suelo_sup", "humedad_suelo_raiz"):
        reg = LinearRegression().fit(_rasgos_humedad(r), r[col])
        humedad[col] = {"coef": [round(float(c), 6) for c in reg.coef_],
                        "intercepto": round(float(reg.intercept_), 6),
                        "r2": round(float(reg.score(_rasgos_humedad(r), r[col])), 3),
                        "min": float(r[col].min()), "max": float(r[col].max())}

    # Probabilidades con la humedad estimada, igual que en tiempo real.
    r_est = r.copy()
    for col, h in humedad.items():
        r_est[col] = _aplicar_humedad(r_est, h)
    p = modelo.predict_proba(r_est[modelo.variables_siat])[:, 1]
    eventos = df["evento"].to_numpy() == 1

    # Umbrales: Amarillo = percentil 90 de todos los días, Naranja = 97, Rojo = 99.
    umbrales = {"Amarillo": float(np.percentile(p, 90)), "Naranja": float(np.percentile(p, 97)),
                "Rojo": float(np.percentile(p, 99))}
    cobertura = {nivel: round(float((p[eventos] >= u).mean()), 3) for nivel, u in umbrales.items()}

    lluvia = df["lluvia_iser_mm"]
    rangos = {
        "lluvia_24h_mm": {
            "min": 0.0, "max": float(np.ceil(lluvia.max())),
            "promedio_dia_lluvioso": round(float(lluvia[lluvia > 0].mean()), 1),
            "p99": round(float(lluvia.quantile(0.99)), 1),
            "maximo_registrado": round(float(lluvia.max()), 1),
            "fecha_maximo": str(lluvia.idxmax().date()),
        },
        "lluvia_30d_mm": {
            "min": 0.0, "max": float(np.ceil(r["lluvia_30d"].max())),
            "promedio": round(float(r["lluvia_30d"].mean()), 1),
            "p99": round(float(r["lluvia_30d"].quantile(0.99)), 1),
            "maximo_registrado": round(float(r["lluvia_30d"].max()), 1),
        },
    }
    return {
        "fuente": "IDEAM ISER Pamplona 16015020 + NASA POWER, " + f"{df.index.min().date()} a {df.index.max().date()}",
        "dias": int(len(df)), "dias_con_evento": int(eventos.sum()),
        "umbrales": {k: round(v, 4) for k, v in umbrales.items()},
        "eventos_sobre_umbral": cobertura,
        "humedad": humedad,
        "rangos": rangos,
    }


def _aplicar_humedad(r, h):
    x = _rasgos_humedad(r)
    valor = x @ np.array(h["coef"]) + h["intercepto"]
    return np.clip(valor, h["min"], h["max"])


# ------------------------------------------------------------------ uso en línea (API)

@lru_cache(maxsize=1)
def _modelo():
    import joblib
    return joblib.load(MODELO)


@lru_cache(maxsize=1)
def meta() -> dict:
    return json.loads(META.read_text(encoding="utf-8"))


def rasgos(lluvia_diaria: list[float], fecha: dt.date) -> dict:
    """Variables del modelo a partir de la lluvia de los últimos días (la última es la de `fecha`).
    Si hay menos de 30 días, los que faltan se toman como secos."""
    serie = [max(0.0, float(v or 0)) for v in lluvia_diaria][-30:]
    serie = [0.0] * (30 - len(serie)) + serie
    r = {f"lluvia_{d}d": sum(serie[-d:]) for d in VENTANAS}
    dia = fecha.timetuple().tm_yday
    r["estacion_sin"] = math.sin(2 * math.pi * dia / 365.25)
    r["estacion_cos"] = math.cos(2 * math.pi * dia / 365.25)
    for col, h in meta()["humedad"].items():
        x = np.array([[r["lluvia_7d"], r["lluvia_30d"], math.log1p(r["lluvia_30d"]),
                       r["estacion_sin"], r["estacion_cos"]]])
        r[col] = float(_aplicar_humedad({"lluvia_7d": x[:, 0], "lluvia_30d": x[:, 1],
                                          "estacion_sin": x[:, 3], "estacion_cos": x[:, 4]}, h)[0])
    return r


def serie_escenario(lluvia_24h: float, lluvia_30d: float) -> list[float]:
    """Lluvia diaria de 30 días para el simulador: el día de hoy con `lluvia_24h` y el resto del
    acumulado repartido por igual en los 29 días anteriores."""
    resto = max(0.0, lluvia_30d - lluvia_24h)
    return [resto / 29] * 29 + [lluvia_24h]


def nivel(probabilidad: float) -> str:
    u = meta()["umbrales"]
    if probabilidad >= u["Rojo"]:
        return "Rojo"
    if probabilidad >= u["Naranja"]:
        return "Naranja"
    if probabilidad >= u["Amarillo"]:
        return "Amarillo"
    return "Verde"


def evaluar(lluvia_diaria: list[float], fecha: dt.date) -> dict:
    """Probabilidad relativa y nivel por lluvia para un día."""
    r = rasgos(lluvia_diaria, fecha)
    modelo = _modelo()
    x = np.array([[r[c] for c in modelo.variables_siat]])
    import pandas as pd
    p = float(modelo.predict_proba(pd.DataFrame(x, columns=modelo.variables_siat))[0, 1])
    return {"fecha": fecha.isoformat(), "probabilidad": round(p, 4), "nivel": nivel(p),
            "lluvia_24h_mm": round(r["lluvia_1d"], 1), "lluvia_72h_mm": round(r["lluvia_3d"], 1),
            "lluvia_30d_mm": round(r["lluvia_30d"], 1),
            "humedad_suelo_estimada": round(r["humedad_suelo_sup"], 2)}


def evaluar_lote(casos: list[tuple[list[float], dt.date]]) -> list[dict]:
    """Igual que `evaluar`, para muchos días a la vez (una sola llamada al modelo)."""
    import pandas as pd
    modelo = _modelo()
    filas = [rasgos(serie, fecha) for serie, fecha in casos]
    p = modelo.predict_proba(pd.DataFrame(filas)[modelo.variables_siat])[:, 1]
    return [{"fecha": fecha.isoformat(), "probabilidad": round(float(pi), 4), "nivel": nivel(float(pi)),
             "lluvia_24h_mm": round(r["lluvia_1d"], 1), "lluvia_72h_mm": round(r["lluvia_3d"], 1),
             "lluvia_30d_mm": round(r["lluvia_30d"], 1), "humedad_suelo_estimada": round(r["humedad_suelo_sup"], 2)}
            for (_, fecha), r, pi in zip(casos, filas, p)]


def alerta_final(clase_susceptibilidad: str, nivel_lluvia: str) -> str:
    return MATRIZ[clase_susceptibilidad][NIVELES.index(nivel_lluvia)]


if __name__ == "__main__":
    m = calcular_meta()
    META.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(m, ensure_ascii=False, indent=2))
