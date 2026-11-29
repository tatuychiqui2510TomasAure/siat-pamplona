"""Área 1: arma data/processed/dataset_v1.csv según docs/CONTRATOS.md.

Une las unidades del DEM (data/interim/unidades_v0.geojson), la lluvia y las
etiquetas de los eventos de SIT-NORTE.

Uso:
    python -m src.datos.dataset
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

from src.datos.eventos import cargar_eventos, etiquetar

RAIZ = Path(__file__).resolve().parents[2]
UNIDADES = RAIZ / "data" / "interim" / "unidades_v0.geojson"
CHIRPS = RAIZ / "data" / "interim" / "chirps_pamplona.npz"
SALIDA = RAIZ / "data" / "processed" / "dataset_v1.csv"

# Promedio de los máximos diarios anuales en la estación IDEAM ISER Pamplona
# (16015020), serie 1997-2026. Se usa mientras no esté la lluvia de CHIRPS;
# al ser igual para todas las unidades, no ayuda al modelo a distinguirlas.
LLUVIA_MAX_24H_ESTACION_MM = 48.4

COLUMNAS = ["id_unidad", "id_microcuenca", "area_km2", "perimetro_km", "pendiente_media_pct", "melton",
            "relieve_m", "kc", "factor_forma", "densidad_drenaje", "tc_min", "lluvia_max_24h_mm",
            "cobertura", "litologia", "x", "y", "etiqueta"]


def construir(salida=SALIDA):
    unidades = gpd.read_file(UNIDADES).to_crs("EPSG:3116")
    unidades = unidades.drop(columns=["n_eventos"], errors="ignore")

    if CHIRPS.exists():
        from src.datos.chirps import lluvia_por_unidad
        unidades["lluvia_max_24h_mm"] = lluvia_por_unidad(unidades, CHIRPS)["lluvia_max_24h_mm"].round(1)
        fuente_lluvia = "CHIRPS v3.0"
    else:
        unidades["lluvia_max_24h_mm"] = LLUVIA_MAX_24H_ESTACION_MM
        fuente_lluvia = "estación ISER Pamplona (valor único)"

    # Aún sin capas de cobertura (IGAC/Sentinel-2) ni geología (SGC)
    unidades["cobertura"] = "sin_dato"
    unidades["litologia"] = "sin_dato"

    unidades = unidades.join(etiquetar(unidades, cargar_eventos()))
    dataset = pd.DataFrame(unidades[COLUMNAS + ["n_eventos", "en_monteadentro"]])
    num = dataset.select_dtypes("number").columns.drop(["id_microcuenca", "n_eventos"])
    dataset[num] = dataset[num].round(4)
    salida.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(salida, index=False, encoding="utf-8")
    print(f"{salida.name}: {len(dataset)} unidades, lluvia de {fuente_lluvia}")
    print(dataset["etiqueta"].value_counts().to_string())
    return dataset


if __name__ == "__main__":
    construir()
