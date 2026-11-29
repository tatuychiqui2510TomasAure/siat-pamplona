# Tareas por área

Aurelio, que tiene los datos, lleva las Áreas 1 y 2 (datos y modelo). El prototipo se divide entre los otros dos integrantes: 3A backend y 3B interfaz. Cada tarea se convierte en un *issue* de GitHub. La columna "Informe" indica en qué sección del documento del profesor queda reflejada.

## Área 1: Datos y preprocesamiento (Aurelio)

| # | Tarea | Informe |
|---|---|---|
| 1.1 | Subir a `data/raw/` el Excel morfométrico y documentar fuentes en `FUENTES.md` (CORPONOR, IDEAM, SIT-NORTE, SGC, IGAC) | 1.2, 2.6 |
| 1.2 | Subdividir las 9 microcuencas en unidades de 0,2 a 1 km² a partir del DEM de 5 m | 1.2 |
| 1.3 | Calcular las variables morfométricas por unidad (`src/datos/morfometria.py`) | 1.4 |
| 1.4 | Integrar lluvia de la estación IDEAM 16015020 | 1.2 |
| 1.5 | Georreferenciar los eventos SIT-NORTE y construir la etiqueta Baja/Media/Alta, cuidando la circularidad | 1.2 |
| 1.6 | Análisis exploratorio (`notebooks/01_exploracion.ipynb`): distribuciones, correlaciones, desbalance | 4.1 |
| 1.7 | Entregar `dataset_v1.csv` y `diccionario_variables.md` según `CONTRATOS.md` | — |
| 1.8 | Modelo de base de datos (diagrama ER, PostGIS) | 2.6 |

## Área 2: Modelo de ML y evaluación (Aurelio)

| # | Tarea | Informe |
|---|---|---|
| 2.1 | Línea base con regresión logística (`src/modelo/entrenar.py`) | 3.1 |
| 2.2 | Random Forest y XGBoost con búsqueda de hiperparámetros | 3.1 |
| 2.3 | Validación espacial GroupKFold por `id_microcuenca` | 4.1 |
| 2.4 | Manejo del desbalance con SMOTE dentro del pipeline | 4.1 |
| 2.5 | Métricas: F1 macro, AUC, matriz de confusión (`src/modelo/evaluar.py`) | 4.1 |
| 2.6 | Explicabilidad con SHAP (gráficos globales y por unidad) | 4.1 |
| 2.7 | Clustering k-means / jerárquico para detectar unidades atípicas | 4.1 |
| 2.8 | Exportar `modelo_v1.joblib` + `modelo_v1.json` y la función `predecir()` | — |
| 2.9 | Redactar marco teórico de las técnicas de IA | 1.4 |

## Área 3A: Backend, base de datos y pruebas (compañero 1)

| # | Tarea | Informe |
|---|---|---|
| 3A.1 | API FastAPI con los endpoints de `CONTRATOS.md`, primero con un modelo de prueba | 3.1 |
| 3A.2 | Base de datos PostgreSQL + PostGIS: tablas de microcuencas, unidades, predicciones (a partir del diagrama ER) | 2.6 |
| 3A.3 | Endpoint `/explicacion/{id_unidad}` que devuelve los valores SHAP | 3.1 |
| 3A.4 | Docker Compose (API + frontend + PostGIS) para levantar todo con un comando | 2.5 |
| 3A.5 | Pruebas unitarias e integración en `tests/` (API, carga del modelo, contratos) | 3.3 |
| 3A.6 | Diagramas de arquitectura y de secuencia actualizados | 2.2, 2.4 |
| 3A.7 | Redactar en el informe: código fuente y pruebas de software | 3.2, 3.3 |

## Área 3B: Interfaz de usuario y documentación (compañero 2)

| # | Tarea | Informe |
|---|---|---|
| 3B.1 | Interfaz React + Leaflet con mapa de microcuencas coloreado por clase (basada en `app/frontend/boceto-siat-pamplona.html`) | 2.3, 3.1 |
| 3B.2 | Pantalla de detalle de cada microcuenca con probabilidades y explicación SHAP | 2.3 |
| 3B.3 | Formulario para que el analista ingrese variables y pida una predicción | 2.3 |
| 3B.4 | Conectar la interfaz a la API (al inicio con datos de ejemplo) | 3.1 |
| 3B.5 | Diagrama de casos de uso actualizado y capturas de las pantallas | 2.1, 2.3 |
| 3B.6 | Manual de usuario, diapositivas y video del prototipo | Anexos |
| 3B.7 | Integrar el documento final, referencias APA y conclusiones | Todo |

## Hitos sugeridos

1. **Semana 1:** estructura del repo, issues creados, dataset de prueba y API con modelo falso.
2. **Semana 2:** `dataset_v1.csv` listo y primeros modelos comparados.
3. **Semana 3:** modelo final integrado en la API y el mapa.
4. **Semana 4:** pruebas, informe, video y entrega.
