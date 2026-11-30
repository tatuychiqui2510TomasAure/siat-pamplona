# Diccionario de `dataset_v1.csv`

Una fila por unidad de análisis (subcuenca entre confluencias, 0,2 a 1 km² en su mayoría) de la cuenca alta del río Pamplonita alrededor de Pamplona. Se genera con `python -m src.datos.dataset`.

| Columna | Unidad | Descripción | Fuente |
|---|---|---|---|
| `id_unidad` | — | Identificador de la unidad | `src/datos/unidades.py` |
| `id_microcuenca` | — | Grupo espacial para GroupKFold (subcuencas de ~1 km² o más, 35 grupos) | DEM |
| `area_km2` | km² | Área | DEM Copernicus GLO-30 |
| `perimetro_km` | km | Perímetro | DEM |
| `pendiente_media_pct` | % | Pendiente media | DEM |
| `melton` | — | Índice de Melton: relieve (km) / √área (km²) | DEM |
| `relieve_m` | m | Desnivel máximo | DEM |
| `kc` | — | Coeficiente de compacidad de Gravelius: 0,282 P / √A | DEM |
| `factor_forma` | — | Factor de forma de Horton: A / L², L = longitud de flujo máxima | DEM |
| `densidad_drenaje` | km/km² | Longitud de cauces (área drenada ≥ 0,05 km²) / área | DEM |
| `tc_min` | min | Tiempo de concentración de Kirpich | DEM |
| `lluvia_max_24h_mm` | mm | Promedio de los máximos diarios anuales. En v1 es el valor de la estación IDEAM ISER Pamplona (48,4 mm), igual para todas; se reemplazará por CHIRPS por unidad | IDEAM / CHIRPS |
| `cobertura` | — | Cobertura del suelo. En v1 es `sin_dato` | Pendiente: IGAC / Sentinel-2 |
| `litologia` | — | Grupo litológico dominante (`igneas`, `metamorficas`, `sedimentarias`, `depositos`). En v1 es `sin_dato` | SGC, Unidades Cronoestratigráficas 2023 (1:1.000.000) |
| `x`, `y` | m | Centroide en EPSG:3116 | DEM |
| `etiqueta` | — | `Baja` (0 eventos), `Media` (1) o `Alta` (2 o más) | SIT-NORTE, puntos críticos |
| `n_eventos` | — | Eventos de remoción en masa, inundación o avenida torrencial dentro de la unidad (columna extra, no entra al modelo) | SIT-NORTE |
| `en_monteadentro` | — | Si la unidad está dentro de la subcuenca Monteadentro (columna extra) | DEM |

Notas:
- Las etiquetas salen de eventos observados, no del método de ponderación manual (evita circularidad).
- Sesgo conocido: los eventos se concentran en el casco urbano, donde se reporta más.
- Distribución v1: 121 Baja, 22 Media, 17 Alta.

## Columnas que agrega `dataset_v2.csv` (al final)

En v2 la columna `cobertura` deja de ser `sin_dato` y toma la clase dominante de ESA WorldCover (`bosque`, `pastos` o `construido`).

| Columna | Unidad | Descripción | Fuente |
|---|---|---|---|
| `pendiente_p90_pct` | % | Pendiente del 10 % más empinado de la unidad | DEM |
| `pct_ladera_fuerte` | % | Porcentaje del área con pendiente mayor a 60 % | DEM |
| `dist_via_m` | m | Distancia del centroide a la vía más cercana | OpenStreetMap |
| `dist_via_principal_m` | m | Distancia a vía primaria, secundaria o terciaria | OpenStreetMap |
| `densidad_vias_km_km2` | km/km² | Longitud de vías dentro de la unidad / área | OpenStreetMap |
| `dist_urbano_m` | m | Distancia a uso residencial/comercial o edificaciones | OpenStreetMap |
| `edificaciones_km2` | 1/km² | Edificaciones mapeadas por km² | OpenStreetMap |
| `pct_bosque`, `pct_pastos`, `pct_cultivos`, `pct_construido` | % | Porcentaje del área de cada cobertura | ESA WorldCover 2021, 10 m |

Las variables de exposición no explican por qué ocurre un evento: explican dónde se **reporta**. Se incluyen para que el modelo no confunda "zona con registro" con "zona con amenaza".

## `dataset_v3.csv`

Igual a v2, pero `lluvia_max_24h_mm` sale de CHIRPS v3.0 (1998-2026, celda de ~5,5 km que contiene el centroide), multiplicado por 1,6 para corregir la subestimación de máximos frente a las estaciones ISER Pamplona y La Caldera. Agrega al final `lluvia_anual_mm` (total anual promedio) y `dias_lluvia_fuerte_anio` (días > 30 mm según CHIRPS sin corregir).

Resultado: la lluvia casi no varía entre unidades (máximo diario 41 a 45 mm; anual 965 a 1.046 mm) porque el área de estudio cabe en pocas celdas de CHIRPS. El modelo v3 no mejora a v2 (F1 macro 0,44 frente a 0,46; AUC 0,74 en ambos). La lluvia actúa como detonante en el tiempo (ver `notebooks/02_lluvia_eventos.ipynb`), no como diferenciador en el espacio a esta escala.
