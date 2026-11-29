"""Pruebas del Área 2 con un dataset de ENSAYO generado al azar.

Los datos son sintéticos: solo comprueban que el pipeline funciona con el
formato de docs/CONTRATOS.md, no dicen nada sobre Monteadentro.
"""

import json

import numpy as np
import pandas as pd
import pytest

from src.modelo.entrenar import ALGORITMOS, entrenar, validar
from src.modelo.predecir import cargar_modelo, predecir
from src.modelo.variables import CLASES, VARIABLES


def dataset_ensayo(n=180, n_microcuencas=9, semilla=0):
    rng = np.random.default_rng(semilla)
    melton = rng.uniform(0.1, 1.3, n)
    pendiente = rng.uniform(20, 70, n)
    puntaje = 2 * melton + pendiente / 40 + rng.normal(0, 0.3, n)
    etiqueta = np.select([puntaje > 3.2, puntaje > 2.2], ["Alta", "Media"], "Baja")
    return pd.DataFrame({
        "id_unidad": [f"U{i:03d}" for i in range(n)],
        "id_microcuenca": rng.integers(1, n_microcuencas + 1, n),
        "area_km2": rng.uniform(0.2, 1.0, n),
        "perimetro_km": rng.uniform(2, 6, n),
        "pendiente_media_pct": pendiente,
        "melton": melton,
        "relieve_m": rng.uniform(200, 900, n),
        "kc": rng.uniform(1.1, 1.8, n),
        "factor_forma": rng.uniform(0.15, 0.6, n),
        "densidad_drenaje": rng.uniform(0.5, 3.5, n),
        "tc_min": rng.uniform(3, 30, n),
        "lluvia_max_24h_mm": rng.uniform(35, 60, n),
        "cobertura": rng.choice(["Bosque", "Pastos", "Cultivos"], n),
        "litologia": rng.choice(["Esquistos", "Neis", "Depositos"], n),
        "x": rng.uniform(4.9e6, 5.0e6, n),
        "y": rng.uniform(2.3e6, 2.4e6, n),
        "etiqueta": etiqueta,
    })


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_validacion_espacial(algoritmo):
    m = validar(dataset_ensayo(), algoritmo)
    assert 0 <= m["f1_macro"] <= 1
    assert m["auc"] is not None and m["auc"] > 0.6  # hay señal real en el ensayo
    assert np.array(m["matriz_confusion"]["valores"]).sum() == 180


def test_particion_sin_una_clase():
    """Si una microcuenca concentra todas las unidades Alta, en algunas
    particiones el modelo no ve esa clase. No debe fallar."""
    df = dataset_ensayo()
    df.loc[df["etiqueta"] == "Alta", "id_microcuenca"] = 1
    for algoritmo in ALGORITMOS:
        validar(df, algoritmo)


def test_entrenar_guarda_y_predice(tmp_path):
    ruta = tmp_path / "dataset_ensayo.csv"
    dataset_ensayo().to_csv(ruta, index=False)
    meta = entrenar(ruta, carpeta_salida=tmp_path, version="ensayo")

    guardado = json.loads((tmp_path / "modelo_ensayo.json").read_text(encoding="utf-8"))
    assert guardado["algoritmo"] in ALGORITMOS
    assert guardado["variables"] == VARIABLES and guardado["clases"] == CLASES
    assert set(meta["comparacion"]) == set(ALGORITMOS)

    modelo = cargar_modelo(tmp_path / "modelo_ensayo.joblib")
    salida = predecir(modelo, dataset_ensayo(n=5, semilla=1))
    assert len(salida) == 5
    assert salida[0]["clase"] in CLASES
    assert abs(sum(salida[0]["probabilidades"].values()) - 1) < 1e-3


def test_predecir_falta_variable(tmp_path):
    ruta = tmp_path / "d.csv"
    dataset_ensayo().to_csv(ruta, index=False)
    entrenar(ruta, algoritmo="regresion_logistica", carpeta_salida=tmp_path, version="t")
    modelo = cargar_modelo(tmp_path / "modelo_t.joblib")
    with pytest.raises(ValueError, match="Faltan variables"):
        predecir(modelo, dataset_ensayo(n=2).drop(columns=["melton"]))


def test_modelo_xgboost_se_carga_desde_otro_proceso(tmp_path):
    """El .joblib debe abrirse sin depender de cómo se ejecutó el entrenamiento."""
    import subprocess
    import sys
    ruta = tmp_path / "d.csv"
    dataset_ensayo().to_csv(ruta, index=False)
    entrenar(ruta, algoritmo="xgboost", carpeta_salida=tmp_path, version="x")
    codigo = f"from src.modelo.predecir import cargar_modelo; cargar_modelo(r'{tmp_path / 'modelo_x.joblib'}')"
    assert subprocess.run([sys.executable, "-c", codigo]).returncode == 0
