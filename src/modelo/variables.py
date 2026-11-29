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

# x, y no entran al modelo: usar coordenadas haría que aprenda "dónde están los
# eventos" en vez de qué condiciones del terreno los explican.
VARIABLES = VARIABLES_NUMERICAS + VARIABLES_CATEGORICAS

COLUMNA_GRUPO = "id_microcuenca"
COLUMNA_ETIQUETA = "etiqueta"
CLASES = ["Baja", "Media", "Alta"]  # el índice de cada clase es su código 0, 1, 2
