"""Área 1: inventario de eventos y etiquetas de las unidades.

Fuente principal: capa pública "REPORTE_PUNTOS_CRITICOS_SGRD_VISTA_TERCERO" de
SIT-NORTE (Gobernación de Norte de Santander), que trae cada evento con
coordenadas, tipo y año. Se guarda una copia en data/raw/eventos/.

Uso:
    python -m src.datos.eventos      # descarga los eventos y las veredas de Pamplona
"""

import json
import urllib.parse
import urllib.request
from pathlib import Path

import geopandas as gpd
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "data" / "raw" / "eventos"
SERVICIOS = "https://services8.arcgis.com/dD73nM2okbQuDi0w/arcgis/rest/services"
CAPA_EVENTOS = f"{SERVICIOS}/REPORTE_PUNTOS_CRITICOS_SGRD_VISTA_TERCERO/FeatureServer/0/query"
CAPA_VEREDAS = f"{SERVICIOS}/Veredas_Pamplona/FeatureServer/0/query"

CAMPOS_EVENTOS = ["municipio", "localidad", "direccion", "nombre_evento", "fecha_ocurrencia",
                  "tipo_evento", "descripcion_evento", "año_ocurrencia"]
# Fenómenos relacionados con avenidas torrenciales y movimientos en masa
TIPOS_RELEVANTES = ["remocion_masa", "inundación", "avenida_torrencial"]


def _consultar(url, donde, campos):
    params = urllib.parse.urlencode({"where": donde, "outFields": ",".join(campos),
                                     "outSR": 4326, "f": "geojson"})
    with urllib.request.urlopen(f"{url}?{params}", timeout=60) as r:
        return json.load(r)


def descargar():
    """Descarga los eventos de Pamplona y las veredas a data/raw/eventos/."""
    CARPETA.mkdir(parents=True, exist_ok=True)
    eventos = _consultar(CAPA_EVENTOS, "upper(municipio) like '%PAMPLONA%'", CAMPOS_EVENTOS)
    veredas = _consultar(CAPA_VEREDAS, "1=1", ["NOMBRE_VER", "CODIGO_VER", "AREA_HA"])
    for nombre, datos in [("sitnorte_puntos_criticos_pamplona.geojson", eventos),
                          ("veredas_pamplona.geojson", veredas)]:
        (CARPETA / nombre).write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    print(f"{len(eventos['features'])} eventos y {len(veredas['features'])} veredas guardados en {CARPETA}")


# Eventos de La Piñuela del estudio previo de Monteadentro, ubicados a mano en
# el plano "SUSCEPTIBILIDAD TOTAL" (EPSG:3116, aproximados).
EVENTOS_ESTUDIO_PREVIO = [
    {"nombre_evento": "Creciente súbita 2011 (La Piñuela)", "tipo_evento": "inundación",
     "fecha_ocurrencia": "2011-04-22", "x": 1155200, "y": 1304650},
    {"nombre_evento": "Remoción en masa septiembre 2025 (La Piñuela)", "tipo_evento": "remocion_masa",
     "fecha_ocurrencia": "2025-09-15", "x": 1155950, "y": 1304400},
    {"nombre_evento": "Avenida torrencial abril 2026 (La Piñuela)", "tipo_evento": "avenida_torrencial",
     "fecha_ocurrencia": "2026-04-15", "x": 1156150, "y": 1304850},
]


def cargar_eventos(solo_relevantes=True, incluir_estudio_previo=True):
    """Eventos de SIT-NORTE (+ los 3 de La Piñuela del estudio previo) en EPSG:3116.
    Las fechas del estudio previo son aproximadas (solo se conoce el mes)."""
    ev = gpd.read_file(CARPETA / "sitnorte_puntos_criticos_pamplona.geojson")
    ev["fecha_ocurrencia"] = pd.to_datetime(ev["fecha_ocurrencia"], unit="ms", errors="coerce")
    ev["fuente"] = "SIT-NORTE"
    ev = ev.to_crs("EPSG:3116")
    if incluir_estudio_previo:
        previos = pd.DataFrame(EVENTOS_ESTUDIO_PREVIO)
        previos = gpd.GeoDataFrame(previos.drop(columns=["x", "y"]),
                                   geometry=gpd.points_from_xy(previos["x"], previos["y"]), crs="EPSG:3116")
        previos["fecha_ocurrencia"] = pd.to_datetime(previos["fecha_ocurrencia"])
        previos["fuente"] = "Estudio previo Monteadentro"
        ev = pd.concat([ev, previos], ignore_index=True)
    if solo_relevantes:
        ev = ev[ev["tipo_evento"].isin(TIPOS_RELEVANTES)]
    return ev


def etiquetar(unidades, eventos):
    """Cuenta los eventos de cada unidad y asigna la etiqueta del documento
    (sección 2.4, paso 2): 0 eventos = Baja, 1 = Media, 2 o más = Alta.

    Las etiquetas vienen de eventos observados, no del método de ponderación
    manual, para no caer en circularidad."""
    cruce = gpd.sjoin(eventos[["tipo_evento", "geometry"]], unidades[["id_unidad", "geometry"]],
                      predicate="within")
    n = cruce.groupby("id_unidad").size().reindex(unidades["id_unidad"]).fillna(0).astype(int)
    etiqueta = pd.cut(n, [-1, 0, 1, float("inf")], labels=["Baja", "Media", "Alta"]).astype(str)
    return pd.DataFrame({"n_eventos": n.values, "etiqueta": etiqueta.values}, index=unidades.index)


if __name__ == "__main__":
    descargar()
