"""Variables de precipitación diaria para el dataset de susceptibilidad.

Formato esperado del archivo (CSV en data/raw/precipitacion/):
    fecha,valor_mm,estacion
    1990-01-01,0.0,16015020
    ...

- IDEAM / DHIME: la descarga de "Precipitación diaria" (PTPM_CON) trae columnas
  como "Fecha" y "Valor". `leer_dhime` las renombra al formato de arriba.
- CHIRPS: si se extrae una serie por microcuenca, la columna "estacion" lleva
  el número de microcuenca y cada unidad recibe sus propias variables.

Con una sola estación, todas las microcuencas reciben el mismo valor y la
variable no ayuda a distinguirlas. Por eso conviene agregar estaciones vecinas
(e interpolar) o usar CHIRPS.
"""

from pathlib import Path

import numpy as np
import pandas as pd

UMBRAL_LLUVIA_FUERTE_MM = 30.0

COLUMNAS_PRECIPITACION = [
    "p_max_diaria_media_mm",   # promedio de los máximos diarios de cada año
    "p_max_diaria_tr10_mm",    # máximo diario para Tr = 10 años (Gumbel)
    "p_anual_media_mm",        # precipitación total anual promedio
    "dias_lluvia_fuerte_anio", # días por año con lluvia > umbral
]


def leer_dhime(ruta: Path) -> pd.DataFrame:
    """Lee un CSV de DHIME y lo deja con columnas fecha, valor_mm, estacion."""
    df = pd.read_csv(ruta)
    renombres = {"Fecha": "fecha", "Valor": "valor_mm", "CodigoEstacion": "estacion"}
    df = df.rename(columns={k: v for k, v in renombres.items() if k in df.columns})
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.normalize()
    df["valor_mm"] = pd.to_numeric(df["valor_mm"], errors="coerce")
    if "estacion" not in df.columns:
        df["estacion"] = ruta.stem
    return df[["fecha", "valor_mm", "estacion"]]


def gumbel_tr(maximos: pd.Series, tr: float) -> float:
    """Máximo esperado para un periodo de retorno tr con la distribución de Gumbel
    (método de momentos)."""
    media, desv = maximos.mean(), maximos.std(ddof=1)
    alfa = desv * np.sqrt(6) / np.pi
    u = media - 0.5772 * alfa
    return u - alfa * np.log(-np.log(1 - 1 / tr))


def variables_por_serie(serie: pd.DataFrame, min_dias_anio: int = 300) -> dict:
    """Calcula las variables de precipitación de una serie diaria.
    Solo usa los años con al menos `min_dias_anio` datos válidos."""
    s = serie.dropna(subset=["valor_mm"]).set_index("fecha")["valor_mm"]
    por_anio = s.groupby(s.index.year)
    validos = por_anio.count() >= min_dias_anio
    anios = validos[validos].index
    s = s[s.index.year.isin(anios)]
    por_anio = s.groupby(s.index.year)

    maximos = por_anio.max()
    return {
        "p_max_diaria_media_mm": maximos.mean(),
        "p_max_diaria_tr10_mm": gumbel_tr(maximos, 10) if len(maximos) > 2 else np.nan,
        "p_anual_media_mm": por_anio.sum().mean(),
        "dias_lluvia_fuerte_anio": (s > UMBRAL_LLUVIA_FUERTE_MM).groupby(s.index.year).sum().mean(),
        "anios_validos": len(anios),
    }


def agregar_precipitacion(df: pd.DataFrame, lluvia: pd.DataFrame | None) -> pd.DataFrame:
    """Agrega las columnas de precipitación al dataset de microcuencas.

    - lluvia = None: crea las columnas vacías (estructura lista, sin datos).
    - una sola estación: el mismo valor para todas las microcuencas.
    - varias series cuyo código de estación es el número de microcuenca
      (p. ej. CHIRPS extraído por microcuenca): un valor por microcuenca.
    """
    df = df.copy()
    if lluvia is None or lluvia.empty:
        for c in COLUMNAS_PRECIPITACION:
            df[c] = np.nan
        return df

    estaciones = lluvia["estacion"].unique()
    if len(estaciones) == 1:
        vars_ = variables_por_serie(lluvia)
        for c in COLUMNAS_PRECIPITACION:
            df[c] = vars_[c]
        return df

    filas = []
    for est, serie in lluvia.groupby("estacion"):
        v = variables_por_serie(serie)
        v["microcuenca"] = int(est)
        filas.append(v)
    tabla = pd.DataFrame(filas)[["microcuenca", *COLUMNAS_PRECIPITACION]]
    return df.merge(tabla, on="microcuenca", how="left")


def lluvia_antecedente(lluvia: pd.DataFrame, fecha_evento: str, dias=(1, 3, 7, 30)) -> dict:
    """Lluvia acumulada en los días previos a un evento (incluye el día del evento).
    Sirve para validar las etiquetas con los eventos históricos."""
    s = lluvia.set_index("fecha")["valor_mm"].sort_index()
    fin = pd.Timestamp(fecha_evento)
    return {f"p_acum_{d}d_mm": s.loc[fin - pd.Timedelta(days=d - 1): fin].sum() for d in dias}
