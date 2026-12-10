"""Área 2: el método de ponderación manual del estudio previo, aplicado a las unidades.

Reconstruye las reglas de calificación (1 a 3) de la hoja «suceptibilidad» y de
la hoja «tablas» del Excel del estudio, con los pesos del estudio, para poder
comparar en cada unidad la clase del método manual con la del modelo
(requisito RF-11).

Diferencias con el estudio:
- El coeficiente de torrencialidad no se calcula por unidad: su peso (8 %) se
  reparte entre los demás, es decir, el índice se divide por la suma de pesos
  usados (92 %).
- La razón de relieve es relieve / longitud de flujo más larga de la unidad
  (columnas `razon_relieve` y `long_cauce_km` de unidades_v0); si no están,
  la longitud se estima desde el factor de forma (L = raíz(área / Rf)).
- Gravelius y factor de forma reciben 1, como en las 9 microcuencas del
  estudio (todas tienen 1 en esos dos parámetros).
Al aplicarlo a las 9 microcuencas del Excel, reproduce su clase en las 9.

Uso:
    from src.modelo.metodo_manual import indice_manual
"""

import numpy as np
import pandas as pd

PESOS = {"melton": 0.18, "razon_relieve": 0.12, "pendiente": 0.10, "tc": 0.12, "densidad_drenaje": 0.10,
         "long_cauce": 0.05, "gravelius": 0.13, "factor_forma": 0.12}  # torrencialidad (0,08) fuera


def _tramos(valor, cortes, califs):
    """Califica `valor` según los cortes (orden ascendente)."""
    return califs[int(np.searchsorted(cortes, valor, side="right"))]


def calificaciones(pendiente, melton, razon_relieve, densidad_drenaje, long_cauce_km, tc_min):
    return {
        "pendiente": _tramos(pendiente, [12, 35], [1, 2, 3]),              # hoja «tablas», tabla 10
        "melton": _tramos(melton, [0.02, 0.6], [1, 2, 3]),                 # SGC (2021), hoja «suceptibilidad»
        "razon_relieve": _tramos(razon_relieve, [0.1, 0.3], [1, 2, 3]),
        "densidad_drenaje": _tramos(densidad_drenaje, [1.8, 3.6], [1, 2, 3]),  # tabla 9
        "long_cauce": _tramos(long_cauce_km, [13, 21], [3, 2, 1]),         # cauce corto = más susceptible
        "tc": _tramos(tc_min, [30, 91], [3, 2, 1]),                        # Tc corto = más susceptible
        "gravelius": 1,
        "factor_forma": 1,
    }


def clase_manual(indice):
    """Rangos del estudio: <= 1,75 Baja, < 3,75 Media, >= 3,75 Alta."""
    return "Baja" if indice <= 1.75 else ("Media" if indice < 3.75 else "Alta")


def indice_manual(fila) -> float:
    """Índice ponderado (1 a 3) de una fila con las columnas de dataset_v2."""
    if "long_cauce_km" in fila and pd.notna(fila["long_cauce_km"]):
        L = fila["long_cauce_km"]
    else:
        L = np.sqrt(fila["area_km2"] / max(fila["factor_forma"], 1e-6))  # km
    c = calificaciones(fila["pendiente_media_pct"], fila["melton"], fila["relieve_m"] / 1000 / L,
                       fila["densidad_drenaje"], L, fila["tc_min"])
    return round(sum(c[k] * w for k, w in PESOS.items()) / sum(PESOS.values()), 2)


def aplicar(df: pd.DataFrame) -> pd.DataFrame:
    indices = df.apply(indice_manual, axis=1)
    return pd.DataFrame({"indice_manual": indices, "clase_manual": indices.map(clase_manual)}, index=df.index)
