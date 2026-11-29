"""Área 1: arma data/processed/dataset_v1.csv y dataset_v2.csv según docs/CONTRATOS.md.

v2 agrega al final variables de terreno, exposición (OpenStreetMap) y
cobertura (ESA WorldCover), y llena `cobertura` con la clase dominante.

Une las unidades del DEM (data/interim/unidades_v0.geojson), la lluvia y las
etiquetas de los eventos de SIT-NORTE.

Uso:
    python -m src.datos.dataset          # v1 y v2
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

from src.datos.eventos import cargar_eventos, etiquetar

RAIZ = Path(__file__).resolve().parents[2]
UNIDADES = RAIZ / "data" / "interim" / "unidades_v0.geojson"
CHIRPS = RAIZ / "data" / "interim" / "chirps_pamplona.npz"
CARPETA = RAIZ / "data" / "processed"

# Promedio de los máximos diarios anuales en la estación IDEAM ISER Pamplona
# (16015020), serie 1997-2026. Se usa mientras no esté la lluvia de CHIRPS;
# al ser igual para todas las unidades, no ayuda al modelo a distinguirlas.
LLUVIA_MAX_24H_ESTACION_MM = 48.4

COLUMNAS = ["id_unidad", "id_microcuenca", "area_km2", "perimetro_km", "pendiente_media_pct", "melton",
            "relieve_m", "kc", "factor_forma", "densidad_drenaje", "tc_min", "lluvia_max_24h_mm",
            "cobertura", "litologia", "x", "y", "etiqueta"]


COLUMNAS_V2 = ["pendiente_p90_pct", "pct_ladera_fuerte", "dist_via_m", "dist_via_principal_m",
               "densidad_vias_km_km2", "dist_urbano_m", "edificaciones_km2",
               "pct_bosque", "pct_pastos", "pct_cultivos", "pct_construido"]


def construir(version="v2"):
    salida = CARPETA / f"dataset_{version}.csv"
    unidades = gpd.read_file(UNIDADES).to_crs("EPSG:3116")
    unidades = unidades.drop(columns=["n_eventos"], errors="ignore")

    if CHIRPS.exists():
        from src.datos.chirps import lluvia_por_unidad
        unidades["lluvia_max_24h_mm"] = lluvia_por_unidad(unidades, CHIRPS)["lluvia_max_24h_mm"].round(1)
        fuente_lluvia = "CHIRPS v3.0"
    else:
        unidades["lluvia_max_24h_mm"] = LLUVIA_MAX_24H_ESTACION_MM
        fuente_lluvia = "estación ISER Pamplona (valor único)"

    unidades["cobertura"] = "sin_dato"
    unidades["litologia"] = "sin_dato"  # en v2 se llena con el mapa geológico del SGC
    columnas = list(COLUMNAS)
    if version != "v1":
        from src.datos.contexto import variables_cobertura, variables_exposicion, variables_geologia
        cobertura = variables_cobertura(unidades)
        unidades["cobertura"] = cobertura.pop("cobertura")
        unidades["litologia"] = variables_geologia(unidades)["litologia"]
        unidades = unidades.join(variables_exposicion(unidades)).join(cobertura)
        columnas += COLUMNAS_V2

    unidades = unidades.join(etiquetar(unidades, cargar_eventos()))
    dataset = pd.DataFrame(unidades[columnas + ["n_eventos", "en_monteadentro"]])
    num = dataset.select_dtypes("number").columns.drop(["id_microcuenca", "n_eventos"])
    dataset[num] = dataset[num].round(4)
    salida.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(salida, index=False, encoding="utf-8")
    print(f"{salida.name}: {len(dataset)} unidades, lluvia de {fuente_lluvia}")
    print(dataset["etiqueta"].value_counts().to_string())
    return dataset


if __name__ == "__main__":
    construir("v1")
    construir("v2")
