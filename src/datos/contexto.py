"""Área 1: variables de contexto por unidad (exposición y cobertura del suelo).

- Exposición, desde OpenStreetMap (Overpass API): distancia a vías, densidad de
  vías, distancia al área urbana y densidad de edificaciones. Los eventos se
  reportan donde hay gente y carreteras; sin estas variables el modelo confunde
  "zona con registro" con "zona con amenaza" (sesgo citado en la propuesta).
- Cobertura del suelo, desde ESA WorldCover 2021 (10 m): porcentaje de bosque,
  arbustal, pastos, cultivos, área construida y suelo desnudo, y la clase
  dominante.

Uso:
    python -m src.datos.contexto     # descarga OSM y el recorte de WorldCover
"""

import json
import urllib.parse
import urllib.request
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds
from shapely.geometry import LineString, Polygon

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_OSM = RAIZ / "data" / "raw" / "osm"
WORLDCOVER_LOCAL = RAIZ / "data" / "raw" / "cobertura" / "worldcover_2021_pamplona.tif"
WORLDCOVER_URL = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
                  "ESA_WorldCover_10m_2021_v200_N06W075_Map.tif")
LIMITES = (-72.76, 7.26, -72.56, 7.46)  # oeste, sur, este, norte
CRS = "EPSG:3116"

CONSULTA_OSM = """[out:json][timeout:90];
(way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|track|service|road|living_street)$"]({s},{o},{n},{e});
 way["landuse"~"^(residential|commercial|industrial|retail)$"]({s},{o},{n},{e});
 way["building"]({s},{o},{n},{e}););
out geom;"""

CLASES_WORLDCOVER = {10: "bosque", 20: "arbustal", 30: "pastos", 40: "cultivos",
                     50: "construido", 60: "desnudo", 80: "agua", 90: "humedal"}


# ---------------------------------------------------------------- descarga

def descargar():
    CARPETA_OSM.mkdir(parents=True, exist_ok=True)
    o, s, e, n = LIMITES
    datos = urllib.parse.urlencode({"data": CONSULTA_OSM.format(s=s, o=o, n=n, e=e)}).encode()
    pedido = urllib.request.Request("https://overpass-api.de/api/interpreter", data=datos,
                                    headers={"User-Agent": "siat-pamplona-proyecto-academico"})
    with urllib.request.urlopen(pedido, timeout=180) as r:
        (CARPETA_OSM / "pamplona_osm.json").write_bytes(r.read())

    WORLDCOVER_LOCAL.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open("/vsicurl/" + WORLDCOVER_URL) as src:
        ventana = from_bounds(*transform_bounds("EPSG:4326", src.crs, *LIMITES), transform=src.transform)
        datos = src.read(1, window=ventana)
        perfil = src.profile | {"height": datos.shape[0], "width": datos.shape[1],
                                "transform": src.window_transform(ventana), "compress": "deflate",
                                "tiled": False, "blockxsize": None, "blockysize": None}
    perfil = {k: v for k, v in perfil.items() if v is not None}
    with rasterio.open(WORLDCOVER_LOCAL, "w", **perfil) as dst:
        dst.write(datos, 1)
    print(f"OSM en {CARPETA_OSM}, WorldCover en {WORLDCOVER_LOCAL}")


# ---------------------------------------------------------------- OSM

def cargar_osm():
    """Devuelve (vias, urbano, edificios) como GeoDataFrames en EPSG:3116."""
    elementos = json.loads((CARPETA_OSM / "pamplona_osm.json").read_text(encoding="utf-8"))["elements"]
    vias, urbano, edificios = [], [], []
    for el in elementos:
        coords = [(p["lon"], p["lat"]) for p in el.get("geometry", [])]
        etiquetas = el.get("tags", {})
        if len(coords) < 2:
            continue
        if "highway" in etiquetas:
            vias.append({"tipo": etiquetas["highway"], "geometry": LineString(coords)})
        elif len(coords) >= 4 and coords[0] == coords[-1]:
            destino = edificios if "building" in etiquetas else urbano
            destino.append({"geometry": Polygon(coords)})
    a_gdf = lambda filas: gpd.GeoDataFrame(filas, geometry="geometry", crs=4326).to_crs(CRS)
    return a_gdf(vias), a_gdf(urbano), a_gdf(edificios)


def variables_exposicion(unidades):
    """Distancias desde el centroide de cada unidad y densidades dentro de ella."""
    vias, urbano, edificios = cargar_osm()
    centroides = unidades.geometry.centroid
    principales = vias[vias["tipo"].isin(["motorway", "trunk", "primary", "secondary", "tertiary"])]
    union_vias, union_principales = vias.union_all(), principales.union_all()
    # Área urbana: polígonos de uso residencial/comercial más edificaciones
    union_urbano = pd.concat([urbano, edificios]).union_all()

    area_km2 = unidades.geometry.area / 1e6
    largo_vias = gpd.overlay(vias[["geometry"]], unidades[["id_unidad", "geometry"]], how="intersection",
                             keep_geom_type=True)
    largo_vias = largo_vias.assign(km=largo_vias.length / 1000).groupby("id_unidad")["km"].sum()
    edif = gpd.sjoin(gpd.GeoDataFrame(geometry=edificios.centroid, crs=CRS),
                     unidades[["id_unidad", "geometry"]], predicate="within").groupby("id_unidad").size()

    return pd.DataFrame({
        "dist_via_m": centroides.distance(union_vias).round(1),
        "dist_via_principal_m": centroides.distance(union_principales).round(1),
        "densidad_vias_km_km2": (unidades["id_unidad"].map(largo_vias).fillna(0) / area_km2).round(3),
        "dist_urbano_m": centroides.distance(union_urbano).round(1),
        "edificaciones_km2": (unidades["id_unidad"].map(edif).fillna(0) / area_km2).round(2),
    }, index=unidades.index)


# ---------------------------------------------------------------- cobertura

def variables_cobertura(unidades):
    """Porcentaje de cada clase de WorldCover dentro de cada unidad."""
    with rasterio.open(WORLDCOVER_LOCAL) as src:
        datos, transform, crs = src.read(1), src.transform, src.crs
    geometrias = unidades.to_crs(crs).geometry
    filas = []
    for geom in geometrias:
        dentro = ~geometry_mask([geom], out_shape=datos.shape, transform=transform)
        valores = datos[dentro]
        total = max(len(valores), 1)
        fila = {f"pct_{nombre}": round(100 * np.sum(valores == codigo) / total, 2)
                for codigo, nombre in CLASES_WORLDCOVER.items()}
        dominante = max(CLASES_WORLDCOVER, key=lambda c: np.sum(valores == c))
        fila["cobertura"] = CLASES_WORLDCOVER[dominante]
        filas.append(fila)
    return pd.DataFrame(filas, index=unidades.index)


if __name__ == "__main__":
    descargar()
