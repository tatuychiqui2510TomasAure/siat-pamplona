# Contratos entre áreas

## 1. Dataset (Área 1 → Área 2)

Archivo: `data/processed/dataset_v1.csv` (UTF-8, separador coma, punto decimal).
Una fila por unidad de análisis (0,2 a 1 km²).

| Columna | Tipo | Descripción |
|---|---|---|
| `id_unidad` | texto | Identificador único de la unidad |
| `id_microcuenca` | entero | Microcuenca a la que pertenece (1 a 9). Se usa para GroupKFold |
| `area_km2` | real | Área |
| `perimetro_km` | real | Perímetro |
| `pendiente_media_pct` | real | Pendiente media |
| `melton` | real | Índice de Melton |
| `relieve_m` | real | Desnivel máximo |
| `kc` | real | Coeficiente de compacidad |
| `factor_forma` | real | Factor de forma |
| `densidad_drenaje` | real | km/km² |
| `tc_min` | real | Tiempo de concentración |
| `lluvia_max_24h_mm` | real | Precipitación máxima en 24 h |
| `cobertura` | texto | Clase de cobertura del suelo |
| `litologia` | texto | Unidad geológica |
| `x`, `y` | real | Centroide (EPSG:3116) |
| `etiqueta` | texto | `Baja`, `Media` o `Alta` |

Se acompaña de `data/processed/diccionario_variables.md` con la fuente de cada variable. Cualquier columna nueva se agrega al final y se sube la versión (`dataset_v2.csv`).

## 2. Modelo (Área 2 → Área 3A)

- `models/modelo_v1.joblib`: pipeline de scikit-learn completo (preprocesamiento + clasificador).
- `models/modelo_v1.json`: metadata con `version`, `algoritmo`, `fecha`, `variables` (lista en orden), `clases` y `metricas` (F1 macro, AUC).

Uso desde la API:

```python
from src.modelo.predecir import cargar_modelo, predecir
modelo = cargar_modelo("models/modelo_v1.joblib")
predecir(modelo, filas)  # -> [{"id_unidad": ..., "clase": "Alta", "probabilidades": {...}}]
```

## 3. API (Área 3A → Área 3B)

- `GET /microcuencas`: lista con geometría y última predicción
- `POST /predecir`: recibe variables de una o varias unidades y devuelve clase y probabilidades
- `GET /explicacion/{id_unidad}`: valores SHAP de esa unidad
