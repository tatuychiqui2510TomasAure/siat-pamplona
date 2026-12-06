"""Área 2: entrenamiento final comparativo de los modelos espaciales.

Compara, con la misma validación espacial repetida (GroupKFold con 5
particiones, repetido con 10 repartos al azar de los grupos), todas las
combinaciones de:
- dataset v1, v2, v3;
- regresión logística, Random Forest, XGBoost;
- balanceo con SMOTE o con pesos de clase.

Repetir la validación muestra cuánto cambian las métricas solo por cómo se
reparten las microcuencas entre entrenamiento y prueba: dos modelos cuya
diferencia es menor que esa variación están empatados.

Uso:
    python -m src.modelo.comparar      # guarda models/comparacion_final.csv
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src.modelo.entrenar import ALGORITMOS, BALANCEOS, validar

RAIZ = Path(__file__).resolve().parents[2]
REPETICIONES = 10
METRICAS = ["f1_macro", "auc", "recall_alta", "auc_evento", "pr_auc_evento"]


def comparar(versiones=("v1", "v2", "v3"), repeticiones=REPETICIONES):
    filas = []
    for v in versiones:
        df = pd.read_csv(RAIZ / "data" / "processed" / f"dataset_{v}.csv")
        for alg in ALGORITMOS:
            for bal in BALANCEOS:
                for rep in range(repeticiones):
                    m = validar(df, alg, balanceo=bal, semilla=rep)
                    filas.append({"version": v, "algoritmo": alg, "balanceo": bal, "rep": rep,
                                  **{k: m[k] for k in METRICAS}})
                print(f"{v} {alg} {bal} listo", flush=True)
    crudo = pd.DataFrame(filas)
    resumen = crudo.groupby(["version", "algoritmo", "balanceo"])[METRICAS].agg(["mean", "std"])
    resumen.columns = [f"{a}_{b}" for a, b in resumen.columns]
    resumen = resumen.sort_values("f1_macro_mean", ascending=False).reset_index()
    salida = RAIZ / "models"
    crudo.to_csv(salida / "comparacion_final_repeticiones.csv", index=False)
    resumen.round(4).to_csv(salida / "comparacion_final.csv", index=False)
    return resumen


if __name__ == "__main__":
    r = comparar()
    pd.set_option("display.width", 250)
    print(r.round(3).to_string(index=False))
