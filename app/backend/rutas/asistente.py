"""POST /api/asistente: preguntas en lenguaje natural sobre el sistema (Gemini + herramientas)."""
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.backend import asistente

router = APIRouter(prefix="/asistente", tags=["Asistente"])


class Mensaje(BaseModel):
    rol: Literal["usuario", "asistente"]
    texto: str = Field(..., max_length=4000)


class PreguntaIn(BaseModel):
    pregunta: str = Field(..., min_length=2, max_length=1000)
    id_unidad: int | None = Field(None, description="Unidad que el usuario está viendo en pantalla")
    historial: list[Mensaje] = Field(default_factory=list, max_length=20)


@router.post("", summary="Preguntarle al asistente")
def preguntar(entrada: PreguntaIn):
    """Responde con datos reales: consulta la ficha de la unidad, el ranking, las métricas, SHAP, el
    diccionario de variables y la alerta por lluvia. No se entrena ni guarda nada."""
    return asistente.preguntar(entrada.pregunta, [m.model_dump() for m in entrada.historial], entrada.id_unidad)
