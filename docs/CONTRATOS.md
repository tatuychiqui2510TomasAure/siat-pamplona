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

Las rutas siguen la Tabla 5 del informe (sección 2.4) y llevan el prefijo `/api`. Las consultas son públicas; solo cargar datos, entrenar y activar modelos exigen token JWT de analista (`Authorization: Bearer <token>`). El detalle de cada ruta (campos, ejemplos, códigos de error) está en la documentación automática `http://localhost:8000/docs` y en `app/backend/README.md`.

| Método | Ruta | Para qué |
|---|---|---|
| POST | `/api/auth/login` | Devuelve el token y el rol |
| GET | `/api/unidades` | Unidades en GeoJSON con clase y probabilidad predichas |
| GET | `/api/unidades/{id}` | Ficha: atributos, predicción, valores SHAP y clase del método manual |
| POST | `/api/prediccion/simular` | Recalcula la predicción con atributos modificados |
| GET | `/api/modelos` | Modelos entrenados con sus métricas |
| POST | `/api/modelos/entrenar` | Lanza un entrenamiento |
| PUT | `/api/modelos/{id}/activar` | Activa un modelo |
| GET | `/api/clusters` | Grupos y unidades anómalas |
| POST | `/api/datos/carga` y GET `/api/datos/carga/{id}` | Carga de archivos y estado de su validación |
| GET | `/api/reportes/{tipo}` | Exporta en `pdf`, `csv` o `geojson` |
| GET | `/api/eventos` | Eventos históricos en GeoJSON |
| GET | `/api/modelos/{id}/importancia` | Importancia aprendida frente al peso manual |
| GET | `/api/estaciones/{codigo}/precipitacion` | Serie de tiempo de lluvia |

Reemplazan a las tres rutas iniciales (`/microcuencas`, `/predecir`, `/explicacion/{id_unidad}`): la lista de unidades es `/api/unidades`, la explicación SHAP viene dentro de la ficha y la predicción de una unidad nueva es `/api/prediccion/simular` sin `id_unidad`.
