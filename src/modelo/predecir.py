"""Área 2: carga del modelo y predicción. Lo usa la API del Área 3A."""
import joblib


def cargar_modelo(ruta):
    return joblib.load(ruta)


def predecir(modelo, filas):
    """filas: DataFrame con las columnas de CONTRATOS.md. Devuelve lista de dicts."""
    raise NotImplementedError
