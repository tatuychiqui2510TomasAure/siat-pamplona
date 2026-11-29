"""Área 2: carga del modelo y predicción. Lo usa la API del Área 3A."""

import joblib
import numpy as np
import pandas as pd

from src.modelo.variables import CLASES, VARIABLES


def cargar_modelo(ruta):
    return joblib.load(ruta)


def predecir(modelo, filas) -> list[dict]:
    """filas: DataFrame (o lista de dicts) con las columnas de CONTRATOS.md.

    Devuelve, por fila:
    {"id_unidad": ..., "clase": "Alta", "probabilidades": {"Baja": 0.1, "Media": 0.2, "Alta": 0.7}}
    """
    filas = pd.DataFrame(filas)
    variables = getattr(modelo, "variables_siat", VARIABLES)
    faltan = set(variables) - set(filas.columns)
    if faltan:
        raise ValueError(f"Faltan variables: {sorted(faltan)}")

    p = modelo.predict_proba(filas[variables])
    probabilidades = np.zeros((len(filas), len(CLASES)))
    probabilidades[:, modelo.classes_] = p

    ids = filas["id_unidad"] if "id_unidad" in filas.columns else pd.Series(range(len(filas)))
    return [
        {
            "id_unidad": id_,
            "clase": CLASES[int(fila.argmax())],
            "probabilidades": {c: round(float(v), 4) for c, v in zip(CLASES, fila)},
        }
        for id_, fila in zip(ids, probabilidades)
    ]
