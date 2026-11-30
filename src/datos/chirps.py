"""Área 1: precipitación diaria satelital CHIRPS v3.0 (0,05°, ~5,5 km) para la
zona de Pamplona.

Lee solo la ventana de la zona de cada archivo diario global, sin descargar
el archivo completo. Son unos 10.600 días entre 1998 y 2026: con 16 hilos
tarda del orden de media hora.

Uso:
    python -m src.datos.chirps            # guarda data/interim/chirps_pamplona.npz
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds

URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/daily/final/rnl/{a}/chirps-v3.0.rnl.{a}.{m:02d}.{d:02d}.tif"
LIMITES = (-72.76, 7.26, -72.56, 7.46)  # oeste, sur, este, norte (mismos del DEM)
RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "data" / "interim" / "chirps_pamplona.npz"
OPCIONES_GDAL = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
                 "GDAL_HTTP_MAX_RETRY": "4", "GDAL_HTTP_RETRY_DELAY": "2",
                 "GDAL_HTTP_TIMEOUT": "60", "GDAL_HTTP_CONNECTTIMEOUT": "20"}


def leer_dia(fecha):
    url = URL.format(a=fecha.year, m=fecha.month, d=fecha.day)
    for intento in range(3):
        try:
            with rasterio.Env(**OPCIONES_GDAL), rasterio.open("/vsicurl/" + url) as src:
                ventana = from_bounds(*LIMITES, transform=src.transform)
                datos = src.read(1, window=ventana).astype("float32")
                transform = src.window_transform(ventana)
            datos[datos < 0] = np.nan
            return fecha, datos, transform
        except Exception:
            time.sleep(2 * (intento + 1))
    return fecha, None, None


def descargar(inicio="1998-01-01", fin=None, hilos=4, salida=SALIDA):
    """Descarga año por año y guarda cada año en data/interim/chirps/ para
    poder retomar si el servidor se cae (vuelve a ejecutar y sigue)."""
    fin = fin or (pd.Timestamp.today() - pd.Timedelta(days=60)).strftime("%Y-%m-%d")
    cache = salida.parent / "chirps"
    cache.mkdir(parents=True, exist_ok=True)
    cubo, transform, faltantes = {}, None, []
    for anio in range(pd.Timestamp(inicio).year, pd.Timestamp(fin).year + 1):
        archivo = cache / f"{anio}.npz"
        fechas = pd.date_range(max(pd.Timestamp(inicio), pd.Timestamp(f"{anio}-01-01")),
                               min(pd.Timestamp(fin), pd.Timestamp(f"{anio}-12-31")))
        if archivo.exists():
            z = np.load(archivo)
            leidos = {pd.Timestamp(f): d for f, d in zip(z["fechas"], z["lluvia"])}
            tr = tuple(z["transform"])
        else:
            leidos, tr, sin_leer = {}, None, []
            with ThreadPoolExecutor(hilos) as ejecutor:
                for fecha, datos, t in ejecutor.map(leer_dia, fechas):
                    if datos is None:
                        sin_leer.append(fecha)
                    else:
                        leidos[fecha], tr = datos, tr or t
            if sin_leer:
                print(f"{anio}: {len(sin_leer)} días sin leer; no se guarda el año, vuelve a ejecutar", flush=True)
                faltantes += sin_leer
                if len(sin_leer) > len(fechas) / 2:
                    # Más de la mitad del año falló: el servidor está caído. Se detiene
                    # para no gastar horas reintentando; al volver a ejecutar retoma.
                    print("SERVIDOR CAÍDO: se detiene la descarga", flush=True)
                    sys.exit(2)
                continue
            np.savez_compressed(archivo, lluvia=np.stack([leidos[f] for f in sorted(leidos)]),
                                fechas=np.array([f.strftime("%Y-%m-%d") for f in sorted(leidos)]),
                                transform=np.array(tr)[:6])
            print(f"{anio}: {len(leidos)} días", flush=True)
        cubo.update(leidos)
        transform = transform or tr
    if faltantes:
        print(f"Faltan {len(faltantes)} días; vuelve a ejecutar para completarlos")
        return faltantes
    dias = sorted(cubo)
    salida.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(salida, lluvia=np.stack([cubo[d] for d in dias]),
                        fechas=np.array([d.strftime("%Y-%m-%d") for d in dias]),
                        transform=np.array(transform)[:6])
    print(f"Guardado {salida} ({len(dias)} días, {len(faltantes)} sin leer)")
    return faltantes



def cargar(ruta=SALIDA):
    """Devuelve (lluvia[dia, fila, col], fechas, transform) del archivo guardado."""
    from affine import Affine
    z = np.load(ruta)
    return z["lluvia"], pd.to_datetime(z["fechas"]), Affine(*z["transform"])


def _gumbel_tr(maximos, tr):
    media, desv = np.mean(maximos), np.std(maximos, ddof=1)
    alfa = desv * np.sqrt(6) / np.pi
    return media - 0.5772 * alfa - alfa * np.log(-np.log(1 - 1 / tr))


def variables_celda(serie, fechas, umbral_mm=30.0, min_dias_anio=300):
    """Variables de lluvia de una serie diaria (mm) de una celda."""
    s = pd.Series(serie, index=fechas).dropna()
    anios = s.groupby(s.index.year).count()
    s = s[s.index.year.isin(anios[anios >= min_dias_anio].index)]
    por_anio = s.groupby(s.index.year)
    maximos = por_anio.max()
    return {
        "lluvia_max_24h_mm": maximos.mean(),
        "lluvia_max_24h_tr10_mm": _gumbel_tr(maximos, 10),
        "lluvia_anual_mm": por_anio.sum().mean(),
        "dias_lluvia_fuerte_anio": (s > umbral_mm).groupby(s.index.year).sum().mean(),
    }


# CHIRPS reproduce bien los totales (correlación mensual 0,89 con ISER Pamplona y
# La Caldera) pero subestima los máximos diarios: 27,3 frente a 49,7 mm en ISER y
# 32,0 frente a 44,5 mm en La Caldera (1999-2026). Se corrigen los máximos con el
# promedio de las dos razones (1,82 y 1,39). Cácota no se usa: tiene muchos
# vacíos y correlación baja (0,68 mensual).
FACTOR_MAXIMOS = 1.6


def lluvia_por_unidad(unidades, ruta=SALIDA, factor_maximos=FACTOR_MAXIMOS):
    """Asigna a cada unidad las variables de lluvia de la celda CHIRPS que
    contiene su centroide (columnas x, y en EPSG:3116). Los máximos diarios se
    multiplican por factor_maximos (corrección con las estaciones del IDEAM)."""
    from pyproj import Transformer
    lluvia, fechas, transform = cargar(ruta)
    lon, lat = Transformer.from_crs(3116, 4326, always_xy=True).transform(unidades["x"].values, unidades["y"].values)
    cols = np.clip(np.floor((lon - transform.c) / transform.a).astype(int), 0, lluvia.shape[2] - 1)
    filas = np.clip(np.floor((lat - transform.f) / transform.e).astype(int), 0, lluvia.shape[1] - 1)
    por_celda = {}
    for f, c in set(zip(filas, cols)):
        por_celda[(f, c)] = variables_celda(lluvia[:, f, c], fechas)
    tabla = pd.DataFrame([por_celda[(f, c)] for f, c in zip(filas, cols)], index=unidades.index)
    for col in ("lluvia_max_24h_mm", "lluvia_max_24h_tr10_mm"):
        tabla[col] = tabla[col] * factor_maximos
    tabla["celda_chirps"] = [f"{f}-{c}" for f, c in zip(filas, cols)]
    return tabla


if __name__ == "__main__":
    descargar(*sys.argv[1:3])
