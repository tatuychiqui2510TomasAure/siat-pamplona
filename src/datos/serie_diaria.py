"""Área 1: serie diaria de clima y eventos de Pamplona para los modelos temporales.

Una fila por día (1981-01-01 a 2026-11-30) con:
- clima de NASA POWER en el punto de Pamplona (lluvia corregida, humedad,
  temperatura y humedad del suelo superficial y de raíces);
- lluvia medida en la estación IDEAM ISER Pamplona (vacíos rellenados con la
  lluvia de NASA POWER, marcados en `lluvia_iser_relleno`);
- `evento` = 1 si ese día hubo al menos un movimiento en masa, flujo,
  avenida torrencial o inundación registrado en Pamplona (SIMMA, SIT-NORTE,
  DesInventar o estudio previo).

Uso:
    python -m src.datos.serie_diaria          # guarda data/processed/serie_diaria.csv
"""

import json
import re
from pathlib import Path

import pandas as pd

from src.datos.eventos import cargar_eventos

RAIZ = Path(__file__).resolve().parents[2]
NASA = RAIZ / "data" / "raw" / "clima" / "nasa_power_pamplona_1981_2026.json"
DHIME = RAIZ / "data" / "raw" / "precipitacion" / "dhime_estaciones_1972_2026.csv"
EVENTOS = RAIZ / "data" / "raw" / "eventos"
SALIDA = RAIZ / "data" / "processed" / "serie_diaria.csv"

NASA_URL = ("https://power.larc.nasa.gov/api/temporal/daily/point?parameters=PRECTOTCORR,RH2M,T2M,GWETTOP,GWETROOT"
            "&community=AG&longitude=-72.65&latitude=7.37&start=19810101&end=20261130&format=JSON")
RENOMBRE_NASA = {"PRECTOTCORR": "lluvia_nasa_mm", "RH2M": "humedad_rel_pct", "T2M": "temp_c",
                 "GWETTOP": "humedad_suelo_sup", "GWETROOT": "humedad_suelo_raiz"}


def clima_nasa():
    datos = json.loads(NASA.read_text(encoding="utf-8"))["properties"]["parameter"]
    df = pd.DataFrame(datos)
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df = df.replace(-999, pd.NA).astype(float)
    return df.rename(columns=RENOMBRE_NASA)


def lluvia_iser():
    d = pd.read_csv(DHIME)
    d = d[d["CodigoEstacion"] == 16015020]
    d["fecha"] = pd.to_datetime(d["Fecha"]).dt.normalize()
    return d.groupby("fecha")["Valor"].sum().rename("lluvia_iser_mm")


def fechas_eventos():
    """Fechas con evento de todas las fuentes que traen fecha."""
    fechas = []
    simma = pd.read_csv(EVENTOS / "simma_pamplona_fechas.txt", sep="\t", header=None,
                        names=["tipo", "fecha", "dep", "mun", "vereda"])
    simma = simma[simma["mun"] == "PAMPLONA"]
    fechas.append(pd.to_datetime(simma["fecha"], dayfirst=True, errors="coerce"))

    ev = cargar_eventos()  # SIT-NORTE + estudio previo, solo tipos relevantes
    fechas.append(ev["fecha_ocurrencia"].dt.normalize())

    texto = (EVENTOS / "desinventar_pamplona.txt").read_text(encoding="utf-8", errors="replace")
    di = re.findall(r"\t(?:FLOOD|LANDSLIDE)\t[^\t]*\t[^\t]*\t[^\t]*\t(\d{4}/\d{2}/\d{2})", texto)
    fechas.append(pd.to_datetime(pd.Series(di)))
    return pd.Series(pd.concat(fechas).dropna().unique()).sort_values()


def construir(salida=SALIDA):
    df = clima_nasa()
    df = df.join(lluvia_iser(), how="left")
    df["lluvia_iser_relleno"] = df["lluvia_iser_mm"].isna().astype(int)
    df["lluvia_iser_mm"] = df["lluvia_iser_mm"].fillna(df["lluvia_nasa_mm"])
    df["evento"] = df.index.isin(fechas_eventos()).astype(int)
    df.index.name = "fecha"
    salida.parent.mkdir(parents=True, exist_ok=True)
    df.round(3).to_csv(salida)
    print(f"{salida.name}: {len(df)} días, {df['evento'].sum()} días con evento "
          f"({df['evento'].mean():.2%}), {df['lluvia_iser_relleno'].mean():.1%} de lluvia ISER rellenada")
    return df


if __name__ == "__main__":
    construir()
