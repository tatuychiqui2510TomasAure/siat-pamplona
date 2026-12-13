"""Área 3A: API de SIAT-Pamplona.

Esqueleto con las rutas de la Tabla 5 del informe (sección 2.4). Responde con datos de
ejemplo para que el frontend pueda conectarse desde ya; ver app/backend/README.md.

Cómo correrla (desde la raíz del repositorio):
    uvicorn app.backend.main:app --reload
Documentación interactiva: http://localhost:8000/docs
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.backend import config
from app.backend.rutas import alerta, asistente, auth, clusters, datos, estaciones, modelos, prediccion, reportes, reportes_ciudadanos, unidades

app = FastAPI(
    title="SIAT-Pamplona API",
    version="0.1.0",
    description=(
        "Sistema inteligente para la predicción de susceptibilidad a avenidas torrenciales "
        "en microcuencas de alta montaña (subcuenca Monteadentro, Pamplona).\n\n"
        "**Modo demo:** las predicciones, SHAP, métricas, grupos y lluvia son de ejemplo. "
        "Cada respuesta lleva la cabecera `X-Datos-Demo: true` mientras sea así.\n\n"
        "Las consultas son públicas. Solo entrenar, activar modelos y cargar datos piden sesión de analista: "
        "haga POST /api/auth/login, copie el `access_token` y péguelo en el botón **Authorize**."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ORIGENES_CORS,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition", "X-Datos-Demo"],  # para que el navegador las pueda leer
)


@app.middleware("http")
async def marcar_datos_demo(request: Request, call_next):
    respuesta = await call_next(request)
    if config.MODO_DEMO:
        respuesta.headers["X-Datos-Demo"] = "true"
    return respuesta


@app.get("/salud", tags=["Estado"])
def salud():
    return {"estado": "ok"}


for modulo in (auth, alerta, asistente, datos, unidades, modelos, prediccion, clusters, reportes, reportes_ciudadanos, estaciones):
    app.include_router(modulo.router, prefix="/api")
