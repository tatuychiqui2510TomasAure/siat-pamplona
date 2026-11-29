"""Construcción del dataset morfométrico de las microcuencas de Monteadentro.

Lee la hoja "suceptibilidad" del Excel de parámetros morfométricos y devuelve
una tabla limpia con una fila por microcuenca: los parámetros morfométricos,
la calificación (1-3) que les dio el método de ponderación manual y el índice
de susceptibilidad total con su categoría.
"""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
EXCEL = RAIZ / "data" / "raw" / "PARAMETROS_MORFOMETRICOS_MONTEADENTRO_.xlsx"
HOJA = "suceptibilidad "  # el nombre en el Excel tiene un espacio al final

# Columnas descriptivas (posición en la hoja -> nombre limpio)
COLUMNAS_BASE = {
    0: "microcuenca",
    1: "area_km2",
    2: "perimetro_km",
    3: "longitud_axial_km",
    4: "ancho_maximo_km",
    5: "ancho_promedio_km",
    6: "indice_alargamiento",
    7: "altura_max_msnm",
    8: "altura_min_msnm",
    9: "numero_escurrimiento",
}

# Parámetros ponderados: (columna del valor, nombre limpio).
# A la derecha de cada valor están su calificación (1-3) y su importancia
# (calificación x peso) en las dos columnas siguientes.
PARAMETROS_PONDERADOS = [
    (10, "pendiente_cuenca_pct"),
    (13, "razon_relieve"),
    (16, "indice_melton"),
    (19, "densidad_drenaje"),
    (22, "coef_torrencialidad"),
    (25, "longitud_cauce_km"),
    (28, "gravelius_kc"),
    (31, "factor_forma_horton"),
    (34, "tc_kirpich_min"),
]

COL_INDICE_TOTAL = 37

# Pesos del método manual (hoja "suceptibilidad", columnas 39-40)
PESOS_MANUALES = {
    "indice_melton": 0.18,
    "razon_relieve": 0.12,
    "pendiente_cuenca_pct": 0.10,
    "tc_kirpich_min": 0.12,
    "densidad_drenaje": 0.10,
    "coef_torrencialidad": 0.08,
    "longitud_cauce_km": 0.05,
    "gravelius_kc": 0.13,
    "factor_forma_horton": 0.12,
}

# Rangos del índice total (hoja "suceptibilidad", columnas 37-38)
def categoria_manual(indice: float) -> str:
    if indice <= 1.75:
        return "Baja"
    if indice < 3.75:
        return "Media"
    return "Alta"


# Calibración con eventos reales del estudio previo: La Piñuela (microcuenca 2)
# pasó de Media a Alta por el evento de abril de 2026, la remoción en masa de
# septiembre de 2025 y la creciente de 2011. Las demás no tienen eventos
# asignados todavía: se dejan vacías para completarlas con SIT-NORTE.
EVENTOS_CONOCIDOS = {2: 3}
NOMBRES_CONOCIDOS = {0: "Los Portillos", 2: "La Piñuela"}


def tc_por_hoja(ruta_excel: Path = EXCEL) -> dict:
    """Lee el tiempo de concentración de Kirpich de la hoja de cada microcuenca
    (hojas "0" a "8"). La hoja resumen tiene copiado por error el Tc de la
    microcuenca 7 (11,92 min) en la 6, cuyo valor real es 7,67 min."""
    hojas = pd.read_excel(ruta_excel, sheet_name=None, header=None)
    tc = {}
    for nombre, hoja in hojas.items():
        if not nombre.strip().isdigit():
            continue
        fila = hoja[hoja.apply(lambda c: c.astype(str).str.contains("Kirpich", case=False)).any(axis=1)]
        valores = pd.to_numeric(fila.iloc[0], errors="coerce").dropna()
        tc[int(nombre)] = float(valores.iloc[-1])
    return tc


def cargar_microcuencas(ruta_excel: Path = EXCEL) -> pd.DataFrame:
    """Devuelve la tabla limpia de microcuencas (una fila por microcuenca)."""
    hoja = pd.read_excel(ruta_excel, sheet_name=HOJA, header=None)

    # Las filas de datos son las que tienen un número de microcuenca en la col. 0
    filas = hoja[pd.to_numeric(hoja[0], errors="coerce").notna()].copy()
    filas = filas[filas[1].notna()]

    df = pd.DataFrame({nombre: filas[col] for col, nombre in COLUMNAS_BASE.items()})
    for col, nombre in PARAMETROS_PONDERADOS:
        df[nombre] = filas[col]
        df[f"calif_{nombre}"] = filas[col + 1]

    df["indice_manual"] = filas[COL_INDICE_TOTAL]
    df = df.apply(pd.to_numeric)
    df["microcuenca"] = df["microcuenca"].astype(int)
    df["tc_kirpich_min"] = df["microcuenca"].map(tc_por_hoja(ruta_excel))
    df["indice_manual"] = df["indice_manual"].round(2)
    df["clase_manual"] = df["indice_manual"].map(categoria_manual)

    df["nombre"] = df["microcuenca"].map(NOMBRES_CONOCIDOS)
    df["eventos_registrados"] = df["microcuenca"].map(EVENTOS_CONOCIDOS).astype("Int64")
    df["clase_calibrada"] = df["clase_manual"]
    df.loc[df["microcuenca"].isin([2]), "clase_calibrada"] = "Alta"

    return df.reset_index(drop=True)


def recalcular_indice(df: pd.DataFrame, pesos: dict = PESOS_MANUALES) -> pd.Series:
    """Recalcula el índice manual (suma de calificación x peso) para verificarlo."""
    return sum(df[f"calif_{p}"] * w for p, w in pesos.items()).round(2)


def parametros_modelo() -> list[str]:
    """Nombres de los atributos numéricos que entran al modelo."""
    return [n for n in COLUMNAS_BASE.values() if n != "microcuenca"] + [
        n for _, n in PARAMETROS_PONDERADOS
    ]
