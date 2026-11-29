"""Pruebas del Área 1: lectura del Excel morfométrico y variables de lluvia."""

import numpy as np
import pandas as pd

from src.datos.microcuencas import cargar_microcuencas, recalcular_indice
from src.datos.precipitacion import agregar_precipitacion, lluvia_antecedente, COLUMNAS_PRECIPITACION


def test_nueve_microcuencas_y_indice_coincide():
    df = cargar_microcuencas()
    assert len(df) == 9
    assert (recalcular_indice(df) - df["indice_manual"]).abs().max() < 1e-9


def test_tc_microcuenca_6_corregido():
    df = cargar_microcuencas().set_index("microcuenca")
    assert round(df.loc[6, "tc_kirpich_min"], 2) == 7.67
    assert round(df.loc[7, "tc_kirpich_min"], 2) == 11.92


def test_precipitacion_una_estacion_y_vacia():
    df = cargar_microcuencas()
    fechas = pd.date_range("2000-01-01", "2009-12-31")
    lluvia = pd.DataFrame({"fecha": fechas, "valor_mm": 1.0, "estacion": "X"})
    lluvia.loc[lluvia["fecha"].dt.day_of_year == 100, "valor_mm"] = 50.0
    con = agregar_precipitacion(df, lluvia)
    assert np.isclose(con["p_max_diaria_media_mm"].iloc[0], 50.0)
    assert np.isclose(con["dias_lluvia_fuerte_anio"].iloc[0], 1.0)
    assert agregar_precipitacion(df, None)[COLUMNAS_PRECIPITACION].isna().all().all()


def test_lluvia_antecedente():
    lluvia = pd.DataFrame({"fecha": pd.date_range("2026-04-01", periods=10), "valor_mm": 2.0})
    r = lluvia_antecedente(lluvia, "2026-04-10", dias=(1, 3))
    assert r == {"p_acum_1d_mm": 2.0, "p_acum_3d_mm": 6.0}
