"""Alerta por lluvia (el "cuándo"): parámetros, simulación y monitoreo con Open-Meteo."""
import datetime as dt
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.modelo import alerta_lluvia

router = APIRouter(prefix="/alerta", tags=["Alerta por lluvia"])

Clase = Literal["Baja", "Media", "Alta"]
Nivel = Literal["Verde", "Amarillo", "Naranja", "Rojo"]


class SimulacionLluviaIn(BaseModel):
    # Límites = máximos registrados en la estación ISER Pamplona (1981-2026), no valores inventados.
    lluvia_24h_mm: float = Field(..., ge=0, le=80, description="Lluvia del día (máx. registrado 76,2 mm)")
    lluvia_30d_mm: float = Field(..., ge=0, le=470, description="Lluvia acumulada de 30 días, incluye el día")
    fecha: dt.date | None = Field(None, description="Para la estacionalidad; por defecto hoy")
    clase_susceptibilidad: Clase | None = Field(None, description="Si se envía, se devuelve la alerta final")


class EvaluacionLluvia(BaseModel):
    fecha: str
    probabilidad: float
    nivel: Nivel
    lluvia_24h_mm: float
    lluvia_72h_mm: float
    lluvia_30d_mm: float
    humedad_suelo_estimada: float


class SimulacionLluviaOut(BaseModel):
    lluvia: EvaluacionLluvia
    alerta_final: Nivel | None = None


@router.get("/parametros", summary="Rangos de los controles, umbrales y matriz de alerta")
def parametros():
    """Rangos reales de la lluvia (percentiles y máximos de la estación), umbrales de cada nivel y
    la matriz susceptibilidad x lluvia. El simulador usa esto para limitar los controles."""
    m = alerta_lluvia.meta()
    return {
        "fuente": m["fuente"],
        "rangos": m["rangos"],
        "umbrales": m["umbrales"],
        "eventos_sobre_umbral": m["eventos_sobre_umbral"],
        "niveles": alerta_lluvia.NIVELES,
        "matriz": alerta_lluvia.MATRIZ,
    }


@router.post("/simular", response_model=SimulacionLluviaOut, summary="Nivel de alerta para un escenario de lluvia")
def simular(entrada: SimulacionLluviaIn):
    fecha = entrada.fecha or dt.date.today()
    lluvia_30d = max(entrada.lluvia_30d_mm, entrada.lluvia_24h_mm)
    evaluacion = alerta_lluvia.evaluar(alerta_lluvia.serie_escenario(entrada.lluvia_24h_mm, lluvia_30d), fecha)
    final = None
    if entrada.clase_susceptibilidad:
        final = alerta_lluvia.alerta_final(entrada.clase_susceptibilidad, evaluacion["nivel"])
    return {"lluvia": evaluacion, "alerta_final": final}


@router.get("/monitoreo", summary="Modo Monitoreo: lluvia real y pronóstico (Open-Meteo) por unidad")
def monitoreo(forzar: bool = False):
    """Lluvia de los últimos 30 días y pronóstico de 7 días en el centroide de cada unidad,
    nivel de lluvia de hoy y de cada día, y alerta final con la susceptibilidad de la unidad.
    Se guarda una hora en memoria; `forzar=true` vuelve a consultar."""
    from fastapi import HTTPException

    from app.backend import monitoreo as mon
    from app.backend import servicios

    try:
        return mon.monitoreo(servicios.coleccion_unidades(), forzar=forzar)
    except OSError as error:  # sin internet o Open-Meteo caído
        raise HTTPException(503, f"No se pudo consultar Open-Meteo: {error}") from error
