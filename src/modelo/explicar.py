"""Área 2: explicabilidad con SHAP.

Uso:
    python -m src.modelo.explicar --version v2
Guarda models/modelo_<v>_importancia.csv y un gráfico de barras en docs/anexos/.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import shap

from src.modelo.predecir import cargar_modelo
from src.modelo.variables import CLASES

RAIZ = Path(__file__).resolve().parents[2]


def valores_shap(modelo, X: pd.DataFrame):
    """Valores SHAP por unidad, variable original y clase: array (n, variables, clases).

    Las columnas one-hot de una variable categórica se suman en la variable
    original, para que la explicación hable de "cobertura" y no de
    "cobertura_bosque"."""
    prep = modelo.named_steps["preprocesar"]
    clasificador = modelo.named_steps["clasificador"]
    Xt = prep.transform(X)
    if hasattr(clasificador, "coef_"):
        explicador = shap.LinearExplainer(clasificador, Xt)
    else:
        explicador = shap.TreeExplainer(clasificador)
    sv = np.asarray(explicador.shap_values(Xt))
    if sv.ndim == 2:  # una sola salida
        sv = sv[:, :, None]
    if sv.shape[0] != len(X):  # formato (clases, n, columnas)
        sv = np.transpose(sv, (1, 2, 0))

    nombres = prep.get_feature_names_out()
    variables = list(getattr(modelo, "variables_siat", X.columns))
    salida = np.zeros((len(X), len(variables), sv.shape[2]))
    for j, nombre in enumerate(nombres):
        transformador, columna = nombre.split("__", 1)
        original = next(v for v in variables if columna == v or columna.startswith(v + "_"))
        salida[:, variables.index(original), :] += sv[:, j, :]
    return salida, variables


def importancia_global(modelo, X):
    """Media del valor absoluto de SHAP por variable (suma de las clases) y la
    contribución media a la clase Alta."""
    sv, variables = valores_shap(modelo, X)
    clases_modelo = list(getattr(modelo, "classes_", range(sv.shape[2])))
    alta = clases_modelo.index(CLASES.index("Alta")) if CLASES.index("Alta") in clases_modelo else -1
    return pd.DataFrame({
        "variable": variables,
        "importancia": np.abs(sv).sum(axis=2).mean(axis=0),
        "shap_medio_alta": sv[:, :, alta].mean(axis=0),
    }).sort_values("importancia", ascending=False).reset_index(drop=True)


def main(version):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    modelo = cargar_modelo(RAIZ / "models" / f"modelo_{version}.joblib")
    df = pd.read_csv(RAIZ / "data" / "processed" / f"dataset_{version}.csv")
    imp = importancia_global(modelo, df[modelo.variables_siat])
    imp.to_csv(RAIZ / "models" / f"modelo_{version}_importancia.csv", index=False)

    fig, ax = plt.subplots(figsize=(7, 6))
    top = imp.head(15).iloc[::-1]
    ax.barh(top["variable"], top["importancia"], color="#2b6cb0")
    ax.set_xlabel("Importancia media |SHAP|")
    ax.set_title(f"Variables que más pesan en el modelo {version}")
    plt.tight_layout()
    salida = RAIZ / "docs" / "anexos" / f"importancia_shap_{version}.png"
    salida.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(salida, dpi=120)
    print(imp.round(4).to_string())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--version", default="v2")
    main(p.parse_args().version)
