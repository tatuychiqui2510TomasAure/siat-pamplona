"""Área 2: entrenamiento de modelos con validación espacial GroupKFold.

Uso:
    python -m src.modelo.entrenar                      # compara los tres y guarda el mejor
    python -m src.modelo.entrenar --algoritmo random_forest

Compara regresión logística, Random Forest y XGBoost. La validación agrupa las
unidades por microcuenca (GroupKFold), así una microcuenca nunca está a la vez
en entrenamiento y en prueba. SMOTE se aplica dentro del pipeline, de modo que
solo ve los datos de entrenamiento de cada partición.
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from src.modelo.evaluar import metricas
from src.modelo.variables import (
    CLASES, COLUMNA_ETIQUETA, COLUMNA_GRUPO, VARIABLES, VARIABLES_CATEGORICAS, VARIABLES_NUMERICAS,
)

SEMILLA = 42
ALGORITMOS = ["regresion_logistica", "random_forest", "xgboost"]
RAIZ = Path(__file__).resolve().parents[2]


class XGBConClases(XGBClassifier):
    """XGBoost exige clases 0..k-1 consecutivas. Si en una partición falta una
    clase (por ejemplo, no hay unidades Media), se recodifican al entrenar y se
    devuelven los códigos originales en classes_ y predict."""

    def fit(self, X, y, **kwargs):
        self.clases_originales_ = np.unique(y)
        y = np.searchsorted(self.clases_originales_, y)
        super().fit(X, y, **kwargs)
        return self

    @property
    def classes_(self):
        return self.clases_originales_

    @classes_.setter
    def classes_(self, valor):
        pass  # XGBoost intenta fijarlo al entrenar; se conserva el original

    def predict(self, X, **kwargs):
        return self.clases_originales_[np.asarray(super().predict(X, **kwargs)).astype(int)]


def _clasificador(algoritmo: str):
    if algoritmo == "regresion_logistica":
        return LogisticRegression(max_iter=2000, class_weight="balanced", random_state=SEMILLA)
    if algoritmo == "random_forest":
        return RandomForestClassifier(
            n_estimators=300, min_samples_leaf=2, class_weight="balanced", random_state=SEMILLA, n_jobs=-1
        )
    if algoritmo == "xgboost":
        return XGBConClases(
            n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
            colsample_bytree=0.8, random_state=SEMILLA, n_jobs=-1, eval_metric="mlogloss",
        )
    raise ValueError(f"Algoritmo desconocido: {algoritmo}. Opciones: {ALGORITMOS}")


def construir_pipeline(algoritmo: str, y_entrenamiento=None) -> Pipeline:
    """Preprocesamiento + SMOTE (si hay suficientes ejemplos) + clasificador."""
    escalar = algoritmo == "regresion_logistica"  # los árboles no necesitan escalar
    preprocesar = ColumnTransformer([
        ("num", StandardScaler() if escalar else "passthrough", VARIABLES_NUMERICAS),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), VARIABLES_CATEGORICAS),
    ])
    pasos = [("preprocesar", preprocesar)]

    if y_entrenamiento is not None:
        conteos = np.bincount(np.asarray(y_entrenamiento), minlength=len(CLASES))
        presentes = conteos[conteos > 0]
        minimo = presentes.min() if len(presentes) else 0
        # SMOTE necesita al menos 2 ejemplos de cada clase para interpolar
        if len(presentes) > 1 and minimo >= 2 and minimo < presentes.max():
            pasos.append(("smote", SMOTE(k_neighbors=min(5, minimo - 1), random_state=SEMILLA)))

    pasos.append(("clasificador", _clasificador(algoritmo)))
    return Pipeline(pasos)


def codificar_etiquetas(etiquetas: pd.Series) -> np.ndarray:
    desconocidas = set(etiquetas) - set(CLASES)
    if desconocidas:
        raise ValueError(f"Etiquetas no válidas: {desconocidas}. Deben ser {CLASES}")
    return etiquetas.map({c: i for i, c in enumerate(CLASES)}).to_numpy()


def _probabilidades_completas(pipeline, X) -> np.ndarray:
    """predict_proba con una columna por cada clase de CLASES, aunque el modelo
    no haya visto alguna clase en su partición de entrenamiento."""
    p = pipeline.predict_proba(X)
    completa = np.zeros((len(X), len(CLASES)))
    completa[:, pipeline.classes_] = p
    return completa


def _ajustar(algoritmo, X, y):
    return construir_pipeline(algoritmo, y).fit(X, y)


def validar(df: pd.DataFrame, algoritmo: str, n_particiones: int = 5) -> dict:
    """Validación cruzada espacial: devuelve métricas sobre las predicciones
    fuera de partición (cada unidad se predice con un modelo que no vio su
    microcuenca)."""
    X, y = df[VARIABLES], codificar_etiquetas(df[COLUMNA_ETIQUETA])
    grupos = df[COLUMNA_GRUPO]
    n = min(n_particiones, grupos.nunique())
    if n < 2:
        raise ValueError("Se necesitan al menos 2 microcuencas para la validación espacial")

    pred = np.zeros(len(df), dtype=int)
    prob = np.zeros((len(df), len(CLASES)))
    for entrenamiento, prueba in GroupKFold(n_splits=n).split(X, y, grupos):
        modelo = _ajustar(algoritmo, X.iloc[entrenamiento], y[entrenamiento])
        prob[prueba] = _probabilidades_completas(modelo, X.iloc[prueba])
        pred[prueba] = prob[prueba].argmax(axis=1)

    resultado = metricas(y, pred, prob)
    resultado["n_particiones"] = n
    return resultado


def entrenar(ruta_dataset="data/processed/dataset_v1.csv", algoritmo="auto",
             carpeta_salida="models", version="v1") -> dict:
    """Compara los algoritmos con validación espacial, reentrena el mejor con
    todos los datos y guarda models/modelo_<version>.joblib y .json."""
    ruta_dataset = Path(ruta_dataset)
    if not ruta_dataset.is_absolute():
        ruta_dataset = RAIZ / ruta_dataset
    df = pd.read_csv(ruta_dataset)
    faltan = set(VARIABLES + [COLUMNA_GRUPO, COLUMNA_ETIQUETA]) - set(df.columns)
    if faltan:
        raise ValueError(f"Faltan columnas en el dataset: {sorted(faltan)}")

    candidatos = ALGORITMOS if algoritmo == "auto" else [algoritmo]
    comparacion = {a: validar(df, a) for a in candidatos}
    # Mayor F1 macro; en empate, mayor recall de la clase Alta
    mejor = max(candidatos, key=lambda a: (comparacion[a]["f1_macro"], comparacion[a]["recall_alta"]))

    modelo = _ajustar(mejor, df[VARIABLES], codificar_etiquetas(df[COLUMNA_ETIQUETA]))
    metadata = {
        "version": version,
        "algoritmo": mejor,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "dataset": ruta_dataset.name,
        "n_unidades": len(df),
        "variables": VARIABLES,
        "clases": CLASES,
        "metricas": comparacion[mejor],
        "comparacion": {a: {k: m[k] for k in ("f1_macro", "auc", "recall_alta")} for a, m in comparacion.items()},
    }

    salida = Path(carpeta_salida)
    if not salida.is_absolute():
        salida = RAIZ / salida
    salida.mkdir(parents=True, exist_ok=True)
    joblib.dump(modelo, salida / f"modelo_{version}.joblib")
    (salida / f"modelo_{version}.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Entrena el modelo de susceptibilidad")
    parser.add_argument("--dataset", default="data/processed/dataset_v1.csv")
    parser.add_argument("--algoritmo", default="auto", choices=["auto", *ALGORITMOS])
    parser.add_argument("--version", default="v1")
    args = parser.parse_args()
    meta = entrenar(args.dataset, args.algoritmo, version=args.version)
    print(json.dumps(meta["comparacion"], indent=2, ensure_ascii=False))
    print(f"Modelo elegido: {meta['algoritmo']}")
