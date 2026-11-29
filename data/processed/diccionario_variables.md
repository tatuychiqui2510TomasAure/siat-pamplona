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
| `litologia` | — | Unidad geológica. En v1 es `sin_dato` | Pendiente: SGC |
| `x`, `y` | m | Centroide en EPSG:3116 | DEM |
| `etiqueta` | — | `Baja` (0 eventos), `Media` (1) o `Alta` (2 o más) | SIT-NORTE, puntos críticos |
| `n_eventos` | — | Eventos de remoción en masa, inundación o avenida torrencial dentro de la unidad (columna extra, no entra al modelo) | SIT-NORTE |
| `en_monteadentro` | — | Si la unidad está dentro de la subcuenca Monteadentro (columna extra) | DEM |

Notas:
- Las etiquetas salen de eventos observados, no del método de ponderación manual (evita circularidad).
- Sesgo conocido: los eventos se concentran en el casco urbano, donde se reporta más.
- Distribución v1: 121 Baja, 22 Media, 17 Alta.
