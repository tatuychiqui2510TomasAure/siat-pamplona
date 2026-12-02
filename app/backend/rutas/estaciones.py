"""GET /api/estaciones/{codigo}/precipitacion: serie de tiempo de lluvia."""
import datetime as dt

from fastapi import APIRouter, Depends, Query

from app.backend import servicios
from app.backend.esquemas import Agregacion, SeriePrecipitacion
from app.backend.seguridad import TODOS, requiere_rol

router = APIRouter(prefix="/estaciones", tags=["Series de tiempo"], dependencies=[Depends(requiere_rol(*TODOS))])


@router.get(
    "/{codigo}/precipitacion",
    response_model=SeriePrecipitacion,
    summary="Serie de precipitación de una estación",
)
def precipitacion(
    codigo: str,
    desde: dt.date | None = Query(None, description="AAAA-MM-DD. Por defecto, un año antes de «hasta»"),
    hasta: dt.date | None = Query(None, description="AAAA-MM-DD. Por defecto, hoy"),
    agregacion: Agregacion = Query(Agregacion.diaria),
):
    """Lluvia de la estación IDEAM 16015020, diaria o sumada por mes.

    No está en la Tabla 5: se agrega por la observación del profesor («implementar series de
    tiempo»). Por ahora devuelve una serie sintética con régimen bimodal.
    """
    hasta = hasta or dt.date.today()
    desde = desde or hasta - dt.timedelta(days=364)
    return servicios.serie_precipitacion(codigo, desde, hasta, agregacion.value)
