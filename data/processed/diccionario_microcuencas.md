# Diccionario de `microcuencas_morfometria.csv`

Tabla a nivel de **microcuenca** (9 filas). No es todavía el `dataset_v1.csv` de `docs/CONTRATOS.md`, que va por unidad de análisis de 0,2 a 1 km²; sirve como base y como referencia del método manual. Se genera con `notebooks/01_exploracion_morfometria.ipynb`.

| Columna | Unidad | Descripción | Fuente |
|---|---|---|---|
| `microcuenca` | — | Número de microcuenca, 0 a 8 (en `CONTRATOS.md` será `id_microcuenca`) | Excel morfométrico |
| `nombre` | — | Solo tienen nombre la 0 (Los Portillos) y la 2 (La Piñuela) | Estudio previo |
| `area_km2` | km² | Área | Excel, hoja `suceptibilidad` |
| `perimetro_km` | km | Perímetro | Excel |
| `longitud_axial_km` | km | Longitud axial | Excel |
| `ancho_maximo_km` | km | Ancho máximo | Excel |
| `ancho_promedio_km` | km | Ancho promedio | Excel |
| `indice_alargamiento` | — | Índice de alargamiento | Excel |
| `altura_max_msnm`, `altura_min_msnm` | m s. n. m. | Cotas máxima y mínima | Excel |
| `numero_escurrimiento` | — | Número de afluentes | Excel |
| `pendiente_cuenca_pct` | % | Pendiente media de la cuenca | Excel |
| `razon_relieve` | — | Razón de relieve | Excel |
| `indice_melton` | — | Índice de Melton | Excel |
| `densidad_drenaje` | km/km² | Densidad de drenaje | Excel |
| `coef_torrencialidad` | — | Coeficiente de torrencialidad | Excel |
| `longitud_cauce_km` | km | Longitud del cauce principal | Excel |
| `gravelius_kc` | — | Coeficiente de compacidad de Gravelius | Excel |
| `factor_forma_horton` | — | Factor de forma de Horton | Excel |
| `tc_kirpich_min` | min | Tiempo de concentración de Kirpich. Se lee de la hoja de cada microcuenca porque la hoja resumen tenía mal el de la 6 | Excel, hojas `0` a `8` |
| `calif_<parámetro>` | 1 a 3 | Calificación que dio el método manual a cada parámetro | Excel |
| `indice_manual` | — | Σ calificación × peso del método manual | Excel |
| `clase_manual` | — | Baja (≤ 1,75), Media o Alta (≥ 3,75) según `indice_manual` | Calculada |
| `eventos_registrados` | — | Eventos conocidos. La Piñuela: creciente 2011, remoción en masa sep. 2025, avenida torrencial abr. 2026 | Plano *SUSCEPTIBILIDAD TOTAL* |
| `clase_calibrada` | — | Clase tras calibrar con eventos (La Piñuela pasa a Alta) | Estudio previo |
| `p_max_diaria_media_mm` | mm | Promedio de los máximos diarios de cada año | IDEAM 16015020 |
| `p_max_diaria_tr10_mm` | mm | Máximo diario para Tr = 10 años (Gumbel) | IDEAM 16015020 |
| `p_anual_media_mm` | mm | Precipitación anual promedio | IDEAM 16015020 |
| `dias_lluvia_fuerte_anio` | días | Días por año con más de 30 mm | IDEAM 16015020 |

Notas:
- La serie de lluvia va de 2020-01-02 a 2026-11-26 (unos 7 años). Con una sola estación las cuatro variables de lluvia son iguales para todas las microcuencas.
- Se usa el índice del Excel (2,40 para La Piñuela); el informe PDF dice 2,24 por un error de transcripción.
