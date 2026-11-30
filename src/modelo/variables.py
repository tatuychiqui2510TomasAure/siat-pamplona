"""Variables y clases del modelo, según docs/CONTRATOS.md (sección 1)."""

VARIABLES_NUMERICAS = [
    "area_km2",
    "perimetro_km",
    "pendiente_media_pct",
    "melton",
    "relieve_m",
    "kc",
    "factor_forma",
    "densidad_drenaje",
    "tc_min",
    "lluvia_max_24h_mm",
]

VARIABLES_CATEGORICAS = ["cobertura", "litologia"]

# Columnas que dataset_v2 agrega al final (CONTRATOS.md: columnas nuevas al
# final y se sube la versión). El entrenamiento usa las que existan.
VARIABLES_NUMERICAS_V2 = [
    "pendiente_p90_pct",       # pendiente del 10 % más empinado de la unidad
    "pct_ladera_fuerte",       # % del área con pendiente > 60 %
    "dist_via_m",              # distancia del centroide a la vía más cercana (OSM)
    "dist_via_principal_m",    # a vía primaria, secundaria o terciaria
    "densidad_vias_km_km2",
    "dist_urbano_m",           # a área residencial o edificaciones (OSM)
    "edificaciones_km2",
    "pct_bosque", "pct_pastos", "pct_cultivos", "pct_construido",  # ESA WorldCover
    "lluvia_anual_mm", "dias_lluvia_fuerte_anio",                  # CHIRPS (dataset_v3)
]

# x, y no entran al modelo: usar coordenadas haría que aprenda "dónde están los
# eventos" en vez de qué condiciones del terreno los explican.
VARIABLES = VARIABLES_NUMERICAS + VARIABLES_CATEGORICAS

COLUMNA_GRUPO = "id_microcuenca"
COLUMNA_ETIQUETA = "etiqueta"
CLASES = ["Baja", "Media", "Alta"]  # el índice de cada clase es su código 0, 1, 2
