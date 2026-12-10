"""Área 1: unidades de análisis a partir del DEM.

Divide el terreno en subcuencas pequeñas (unidades de análisis) siguiendo la
red de drenaje, y calcula sus variables morfométricas. Todo se hace con numpy,
sin QGIS:

1. Recorta el DEM y lo reproyecta a MAGNA-SIRGAS Colombia Bogotá (EPSG:3116).
2. Rellena depresiones (priority-flood con un incremento mínimo, para que
   todas las celdas tengan salida).
3. Calcula la dirección de flujo D8 y el área acumulada.
4. Define la red de cauces (celdas con área drenada mayor a un umbral) y corta
   una unidad en cada tramo entre confluencias.
5. Calcula área, perímetro, pendiente, relieve, Melton, Gravelius, factor de
   forma, densidad de drenaje y tiempo de concentración de Kirpich por unidad.
"""

import heapq
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import shapes
from rasterio.warp import Resampling, calculate_default_transform, reproject, transform_bounds
from rasterio.windows import from_bounds
from shapely.geometry import shape

CRS_PROYECTO = "EPSG:3116"  # MAGNA-SIRGAS / Colombia Bogotá, el de docs/CONTRATOS.md

# Vecinos D8: (fila, columna), en el orden 0..7
DESPLAZAMIENTOS = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
SIN_SALIDA = -1


# ---------------------------------------------------------------- DEM

def leer_dem(ruta, limites_wgs84, resolucion=30.0):
    """Recorta el DEM a (oeste, sur, este, norte) en grados y lo reproyecta a
    EPSG:3116 con la resolución dada. Devuelve (matriz, transform)."""
    with rasterio.open(ruta) as src:
        ventana = from_bounds(*transform_bounds("EPSG:4326", src.crs, *limites_wgs84), transform=src.transform)
        datos = src.read(1, window=ventana).astype("float64")
        transform_origen = src.window_transform(ventana)
        crs_origen = src.crs
        alto, ancho = datos.shape
        izq, abajo, der, arriba = rasterio.windows.bounds(ventana, src.transform)

    transform, ancho_d, alto_d = calculate_default_transform(
        crs_origen, CRS_PROYECTO, ancho, alto, izq, abajo, der, arriba, resolution=resolucion
    )
    destino = np.full((alto_d, ancho_d), np.nan)
    reproject(datos, destino, src_transform=transform_origen, src_crs=crs_origen,
              dst_transform=transform, dst_crs=CRS_PROYECTO, resampling=Resampling.bilinear,
              dst_nodata=np.nan)
    return destino, transform


# ---------------------------------------------------------------- hidrología

def rellenar_depresiones(dem, epsilon=1e-3):
    """Priority-flood (Barnes et al., 2014) con incremento epsilon: el
    resultado no tiene depresiones ni zonas planas sin salida."""
    filas, cols = dem.shape
    lleno = dem.copy()
    visitado = np.isnan(dem)
    cola = []
    for f in range(filas):
        for c in range(cols):
            borde = f in (0, filas - 1) or c in (0, cols - 1)
            if not visitado[f, c] and (borde or any(
                    0 <= f + df < filas and 0 <= c + dc < cols and np.isnan(dem[f + df, c + dc])
                    for df, dc in DESPLAZAMIENTOS)):
                heapq.heappush(cola, (lleno[f, c], f, c))
                visitado[f, c] = True
    while cola:
        z, f, c = heapq.heappop(cola)
        for df, dc in DESPLAZAMIENTOS:
            fv, cv = f + df, c + dc
            if 0 <= fv < filas and 0 <= cv < cols and not visitado[fv, cv]:
                visitado[fv, cv] = True
                lleno[fv, cv] = max(lleno[fv, cv], z + epsilon)
                heapq.heappush(cola, (lleno[fv, cv], fv, cv))
    return lleno


def direccion_flujo(dem, tam_celda):
    """D8: índice (0..7) del vecino de mayor pendiente descendente, o -1."""
    filas, cols = dem.shape
    relleno = np.pad(dem, 1, constant_values=np.nan)
    mejor = np.zeros((filas, cols))
    direccion = np.full((filas, cols), SIN_SALIDA, dtype=np.int8)
    for i, (df, dc) in enumerate(DESPLAZAMIENTOS):
        vecino = relleno[1 + df:1 + df + filas, 1 + dc:1 + dc + cols]
        distancia = tam_celda * (np.sqrt(2) if df and dc else 1)
        pendiente = np.where(np.isnan(vecino), -np.inf, (dem - vecino) / distancia)
        mas = pendiente > mejor
        mejor[mas], direccion[mas] = pendiente[mas], i
    direccion[np.isnan(dem)] = SIN_SALIDA
    return direccion


def celda_abajo(direccion):
    """Índice lineal de la celda a la que drena cada celda (-1 si sale)."""
    filas, cols = direccion.shape
    f, c = np.indices(direccion.shape)
    df = np.array([d[0] for d in DESPLAZAMIENTOS] + [0])[direccion]
    dc = np.array([d[1] for d in DESPLAZAMIENTOS] + [0])[direccion]
    fa, ca = f + df, c + dc
    dentro = (direccion >= 0) & (fa >= 0) & (fa < filas) & (ca >= 0) & (ca < cols)
    return np.where(dentro, fa * cols + ca, -1).ravel()


def acumulacion(dem_lleno, abajo):
    """Número de celdas que drenan a cada celda (incluida ella misma)."""
    orden = np.argsort(-np.nan_to_num(dem_lleno.ravel(), nan=-1e9), kind="stable")
    acc = np.ones(abajo.size)
    acc[np.isnan(dem_lleno.ravel())] = 0
    for i in orden:
        j = abajo[i]
        if j >= 0:
            acc[j] += acc[i]
    return acc.reshape(dem_lleno.shape), orden


def etiquetar_subcuencas(abajo, acc_celdas, orden, umbral_celdas):
    """Corta una subcuenca en cada tramo de cauce entre confluencias.

    Un punto de salida es una celda de cauce cuya celda de abajo no es cauce,
    sale del área, o es una confluencia (recibe dos o más cauces)."""
    cauce = acc_celdas.ravel() >= umbral_celdas
    abajo_valido = np.where(abajo >= 0, abajo, 0)
    llegan = np.bincount(abajo_valido[cauce & (abajo >= 0)], minlength=abajo.size)
    salida = cauce & ((abajo < 0) | ~cauce[abajo_valido] | (llegan[abajo_valido] >= 2))

    etiqueta = np.zeros(abajo.size, dtype=np.int64)
    siguiente = 1
    for i in orden[::-1]:  # de abajo hacia arriba
        if acc_celdas.ravel()[i] == 0:
            continue
        if salida[i]:
            etiqueta[i] = siguiente
            siguiente += 1
        elif abajo[i] >= 0:
            etiqueta[i] = etiqueta[abajo[i]]
    return etiqueta.reshape(acc_celdas.shape), salida.reshape(acc_celdas.shape)


def unir_pequenas(etiqueta, abajo, orden, minimo_celdas):
    """Une cada subcuenca con menos de minimo_celdas a la subcuenca a la que
    drena. Las piezas diminutas aparecen en las confluencias."""
    et = etiqueta.ravel().copy()
    while True:
        conteo = np.bincount(et)
        pequenas = set(np.flatnonzero((conteo > 0) & (conteo < minimo_celdas))) - {0}
        if not pequenas:
            break
        destino = {}
        for i in orden:  # de arriba hacia abajo: la última celda vista es la salida
            if et[i] in pequenas:
                j = abajo[i]
                destino[et[i]] = et[j] if j >= 0 and et[j] != et[i] else destino.get(et[i], 0)
        cambio = False
        for origen, dest in destino.items():
            if dest and dest != origen:
                et[et == origen] = dest
                cambio = True
        if not cambio:
            break
    return et.reshape(etiqueta.shape)


def cuenca_de(abajo, orden, celda_salida, forma):
    """Máscara de todas las celdas que drenan a celda_salida (índice lineal)."""
    dentro = np.zeros(abajo.size, dtype=bool)
    dentro[celda_salida] = True
    for i in orden[::-1]:
        if abajo[i] >= 0 and dentro[abajo[i]]:
            dentro[i] = True
    return dentro.reshape(forma)


def salida_cercana(acc, transform, x, y, radio_m=300):
    """Celda de mayor acumulación dentro de un radio del punto (x, y en EPSG:3116)."""
    filas, cols = np.indices(acc.shape)
    cx = transform.c + (cols + 0.5) * transform.a
    cy = transform.f + (filas + 0.5) * transform.e
    cerca = (cx - x) ** 2 + (cy - y) ** 2 <= radio_m ** 2
    return int(np.argmax(np.where(cerca, acc, -1)))


# ---------------------------------------------------------------- variables

def _distancia_al_desague(abajo, orden, etiqueta, tam_celda, forma):
    """Longitud de flujo desde cada celda hasta la salida de su unidad (m)."""
    filas, cols = forma
    paso = np.full(abajo.size, tam_celda)
    valido = abajo >= 0
    diagonal = (np.abs(np.arange(abajo.size)[valido] // cols - abajo[valido] // cols) == 1) & \
               (np.abs(np.arange(abajo.size)[valido] % cols - abajo[valido] % cols) == 1)
    paso[np.flatnonzero(valido)[diagonal]] = tam_celda * np.sqrt(2)
    et = etiqueta.ravel()
    dist = np.zeros(abajo.size)
    for i in orden[::-1]:
        j = abajo[i]
        if j >= 0 and et[j] == et[i]:
            dist[i] = dist[j] + paso[i]
    return dist


def variables_unidades(dem, dem_lleno, abajo, orden, acc, etiqueta, transform,
                       mascara, umbral_drenaje_celdas):
    """Tabla con las variables morfométricas de cada unidad dentro de la máscara."""
    tam = transform.a
    area_celda = tam * tam
    forma = dem.shape
    filas, cols = np.indices(forma)

    gy, gx = np.gradient(dem, tam)
    pendiente_pct = np.hypot(gx, gy) * 100
    dist = _distancia_al_desague(abajo, orden, etiqueta, tam, forma)
    drenaje = acc >= umbral_drenaje_celdas
    # Nacimientos (cauces de orden 1): celdas de cauce a las que no llega ningún otro cauce
    d_plano = drenaje.ravel()
    llegan = np.bincount(abajo[d_plano & (abajo >= 0)], minlength=abajo.size)
    nacimiento = (d_plano & (llegan == 0)).reshape(drenaje.shape)

    et = np.where(mascara, etiqueta, 0)
    tabla = pd.DataFrame({
        "unidad": et.ravel(),
        "z": dem.ravel(),
        "pend": pendiente_pct.ravel(),
        "dist": dist,
        "drenaje": drenaje.ravel(),
        "nacimiento": nacimiento.ravel(),
        "x": (transform.c + (cols + 0.5) * tam).ravel(),
        "y": (transform.f + (filas + 0.5) * transform.e).ravel(),
    })
    tabla = tabla[tabla["unidad"] > 0]
    g = tabla.groupby("unidad")
    resumen = pd.DataFrame({
        "n_celdas": g.size(),
        "z_max": g["z"].max(),
        "z_min": g["z"].min(),
        "pendiente_media_pct": g["pend"].mean(),
        "pendiente_p90_pct": g["pend"].quantile(0.9),
        "pct_ladera_fuerte": g["pend"].apply(lambda v: 100 * (v > 60).mean()),
        "longitud_flujo_m": g["dist"].max(),
        "celdas_drenaje": g["drenaje"].sum(),
        "nacimientos": g["nacimiento"].sum(),
        "x": g["x"].mean(),
        "y": g["y"].mean(),
    })

    poligonos = [
        (int(v), shape(geo)) for geo, v in shapes(et.astype("int32"), mask=et > 0, transform=transform)
    ]
    geometria = gpd.GeoDataFrame(poligonos, columns=["unidad", "geometry"], crs=CRS_PROYECTO)
    geometria = geometria.dissolve(by="unidad")

    r = resumen.join(geometria)
    area_km2 = r["n_celdas"] * area_celda / 1e6
    relieve = r["z_max"] - r["z_min"]
    longitud_km = (r["longitud_flujo_m"] + tam) / 1000
    perimetro_km = gpd.GeoSeries(r["geometry"], crs=CRS_PROYECTO).length / 1000
    pendiente_cauce = (relieve / (longitud_km * 1000)).clip(lower=1e-4)

    salida = pd.DataFrame({
        "id_unidad": [f"U{u:04d}" for u in r.index],
        "area_km2": area_km2,
        "perimetro_km": perimetro_km,
        "pendiente_media_pct": r["pendiente_media_pct"],
        "pendiente_p90_pct": r["pendiente_p90_pct"],
        "pct_ladera_fuerte": r["pct_ladera_fuerte"],
        "melton": (relieve / 1000) / np.sqrt(area_km2),
        "relieve_m": relieve,
        "kc": 0.282 * perimetro_km / np.sqrt(area_km2),
        "factor_forma": area_km2 / longitud_km ** 2,
        "densidad_drenaje": r["celdas_drenaje"] * tam / 1000 / area_km2,
        # Kirpich: tc [min] = 0,0195 L^0,77 S^-0,385, con L en m y S en m/m
        "tc_min": 0.0195 * (longitud_km * 1000) ** 0.77 * pendiente_cauce ** -0.385,
        # Para el método manual y la API (no entran al modelo)
        "long_cauce_km": longitud_km,
        "razon_relieve": relieve / 1000 / longitud_km,
        "coef_torrencialidad": r["nacimientos"] / area_km2,  # cauces de orden 1 por km²
        "x": r["x"],
        "y": r["y"],
    }, index=r.index)
    return gpd.GeoDataFrame(salida, geometry=r["geometry"], crs=CRS_PROYECTO)


# ---------------------------------------------------------------- todo junto

# Puntos de referencia en EPSG:3116, tomados del DEM y del plano de susceptibilidad
SALIDA_MONTEADENTRO = (1156769, 1306291)   # da 10,98 km² (el estudio reporta 10,75)
SALIDA_AREA_ESTUDIO = (1161200, 1310800)   # río Pamplonita aguas abajo de Pamplona, ~81 km²
LIMITES_DEM_WGS84 = (-72.76, 7.26, -72.56, 7.46)

# Eventos de La Piñuela ubicados en el plano "SUSCEPTIBILIDAD TOTAL" (aproximados)
EVENTOS_PLANO = [
    {"evento": "Creciente súbita 2011", "x": 1155200, "y": 1304650},
    {"evento": "Remoción en masa septiembre 2025", "x": 1155950, "y": 1304400},
    {"evento": "Avenida torrencial abril 2026", "x": 1156150, "y": 1304850},
]


def construir_unidades(ruta_dem, umbral_unidad_km2=0.25, umbral_grupo_km2=1.0,
                       minimo_km2=0.05, umbral_drenaje_km2=0.05, resolucion=30.0):
    """Genera las unidades de análisis del área de estudio con sus variables.

    - umbral_unidad_km2: área drenada a partir de la cual una celda es cauce
      para cortar unidades (controla el tamaño de las unidades).
    - umbral_grupo_km2: lo mismo, para los grupos de validación espacial
      (id_microcuenca), del tamaño de las microcuencas del estudio previo.
    """
    dem, transform = leer_dem(ruta_dem, LIMITES_DEM_WGS84, resolucion)
    lleno = rellenar_depresiones(dem)
    abajo = celda_abajo(direccion_flujo(lleno, transform.a))
    acc, orden = acumulacion(lleno, abajo)
    km2 = transform.a ** 2 / 1e6

    area_estudio = cuenca_de(abajo, orden, salida_cercana(acc, transform, *SALIDA_AREA_ESTUDIO), acc.shape)
    monteadentro = cuenca_de(abajo, orden, salida_cercana(acc, transform, *SALIDA_MONTEADENTRO, 30), acc.shape)

    unidades, _ = etiquetar_subcuencas(abajo, acc, orden, int(umbral_unidad_km2 / km2))
    unidades = unir_pequenas(np.where(area_estudio, unidades, 0), abajo, orden, int(minimo_km2 / km2))
    grupos, _ = etiquetar_subcuencas(abajo, acc, orden, int(umbral_grupo_km2 / km2))
    grupos = unir_pequenas(np.where(area_estudio, grupos, 0), abajo, orden, int(0.3 / km2))

    gdf = variables_unidades(dem, lleno, abajo, orden, acc, unidades, transform,
                             area_estudio, int(umbral_drenaje_km2 / km2))

    # Grupo y pertenencia a Monteadentro: el valor mayoritario dentro de cada unidad
    et = unidades.ravel()
    sel = et > 0
    tabla = pd.DataFrame({"u": et[sel], "g": grupos.ravel()[sel], "m": monteadentro.ravel()[sel]})
    grupo = tabla.groupby("u")["g"].agg(lambda s: s.mode().iloc[0])
    gdf["id_microcuenca"] = pd.factorize(grupo.reindex(gdf.index))[0] + 1
    gdf["en_monteadentro"] = tabla.groupby("u")["m"].mean().reindex(gdf.index) > 0.5

    eventos = gpd.GeoDataFrame(EVENTOS_PLANO, geometry=gpd.points_from_xy(
        [e["x"] for e in EVENTOS_PLANO], [e["y"] for e in EVENTOS_PLANO]), crs=CRS_PROYECTO)
    cruce = gpd.sjoin(eventos, gdf[["geometry"]], predicate="within")
    col = "index_right" if "index_right" in cruce.columns else gdf.index.name
    gdf["n_eventos"] = cruce.groupby(col).size().reindex(gdf.index).fillna(0).astype(int)

    columnas = ["id_unidad", "id_microcuenca", "en_monteadentro", "area_km2", "perimetro_km",
                "pendiente_media_pct", "melton", "relieve_m", "kc", "factor_forma",
                "densidad_drenaje", "tc_min", "pendiente_p90_pct", "pct_ladera_fuerte",
                "long_cauce_km", "razon_relieve", "coef_torrencialidad",
                "x", "y", "n_eventos", "geometry"]
    return gdf[columnas].reset_index(drop=True)
