# SIAT-Pamplona

Sistema inteligente de alerta temprana que predice la **susceptibilidad a avenidas torrenciales** en las microcuencas de la subcuenca **Monteadentro** (Pamplona, Norte de Santander) usando aprendizaje automático.

Proyecto de curso de Sistemas Inteligentes, Ingeniería de Sistemas, Universidad de Pamplona (2026-2).

## Integrantes y áreas

| Área | Responsable | Qué hace | Carpetas |
|---|---|---|---|
| 1. Datos y preprocesamiento | Aurelio | Morfometría, unidades de análisis, lluvia, eventos, etiquetas y dataset final | `data/`, `src/datos/`, `notebooks/01_*` |
| 2. Modelo de ML y evaluación | Aurelio | Entrenamiento, validación espacial, métricas, SHAP y exportación del modelo | `src/modelo/`, `models/`, `notebooks/02_*` |
| 3A. Backend y pruebas | _(compañero 1)_ | API FastAPI, base de datos PostGIS, Docker y pruebas de software | `app/backend/`, `tests/`, `docker-compose.yml` |
| 3B. Interfaz y documentación | _(compañero 2)_ | Mapa React + Leaflet, pantallas, manual de usuario, diapositivas, video e informe final | `app/frontend/`, `docs/` |

El detalle de tareas de cada área está en [docs/TAREAS.md](docs/TAREAS.md) y las reglas de trabajo en [CONTRIBUTING.md](CONTRIBUTING.md).

## Estructura

```
data/
  raw/          Datos originales sin tocar (DEM, Excel morfométrico, lluvias, eventos)
  interim/      Datos intermedios
  processed/    Dataset final para el modelo (dataset_v1.csv) + diccionario
src/
  datos/        Scripts de limpieza, cálculo de variables y etiquetado (Área 1)
  modelo/       Entrenamiento, evaluación y predicción (Área 2)
models/         Modelos entrenados (.joblib) y su metadata (Área 2)
notebooks/      01_* exploración de datos, 02_* experimentos de modelos
app/
  backend/      API FastAPI que sirve las predicciones (Área 3A)
  frontend/     Interfaz web con mapa, React + Leaflet (Área 3B)
tests/          Pruebas de software (Área 3A)
docs/
  informe/      Documento final del curso
  anexos/       Manual de usuario, diapositivas, enlace al video
```

## Cómo se conectan las áreas

```
Área 1 ──> dataset_v1.csv ──> Área 2 ──> modelo_v1.joblib ──> 3A (API) ──> JSON ──> 3B (interfaz)
```

Los formatos del dataset, del modelo y de la API están fijados en [docs/CONTRATOS.md](docs/CONTRATOS.md). Si alguien necesita cambiarlos, lo acuerda primero con el área que los usa.

## Instalación rápida

```bash
git clone <url-del-repositorio>
cd siat-pamplona
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

## Tecnologías

Python 3.11, pandas, geopandas, scikit-learn, XGBoost, imbalanced-learn, SHAP, FastAPI, React + Leaflet, PostgreSQL + PostGIS, Docker.
