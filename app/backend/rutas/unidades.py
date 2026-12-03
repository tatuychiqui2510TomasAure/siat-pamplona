"""GET /api/unidades, GET /api/unidades/{id} y GET /api/eventos (vista Mapa y Ficha)."""
from fastapi import APIRouter, Depends, Query

from app.backend import servicios
from app.backend.esquemas import Clase, ColeccionEventos, ColeccionUnidades, FichaUnidad
from app.backend.seguridad import TODOS, requiere_rol

router = APIRouter(tags=["Unidades"], dependencies=[Depends(requiere_rol(*TODOS))])


@router.get("/unidades", response_model=ColeccionUnidades, summary="Unidades como GeoJSON con su predicción")
def listar_unidades(
    clase: Clase | None = Query(None, description="Filtra por clase predicha"),
    cuenca: str | None = Query(None, description="Filtra por cuenca, p. ej. Monteadentro"),
):
    """GeoJSON (EPSG:4326, listo para Leaflet) con la clase y la probabilidad de cada unidad.

    `meta` trae los indicadores de la vista Mapa y se calcula sobre las unidades devueltas.
    """
    return servicios.coleccion_unidades(clase, cuenca)


@router.get("/unidades/{id_unidad}", response_model=FichaUnidad, summary="Ficha de una unidad")
def ficha_unidad(id_unidad: int):
    """Atributos, predicción, explicación SHAP, clase del método manual y eventos de la unidad."""
    return servicios.ficha_unidad(id_unidad)


@router.get("/eventos", response_model=ColeccionEventos, summary="Eventos históricos como GeoJSON")
def listar_eventos():
    """Capa de eventos históricos del mapa (RF-08). No está en la Tabla 5 del informe."""
    return servicios.eventos_geojson()
