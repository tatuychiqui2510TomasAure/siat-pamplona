"""GET /api/reportes/{tipo}"""
import json

from fastapi import APIRouter, Depends, HTTPException, Response

from app.backend import servicios
from app.backend.esquemas import ColeccionUnidades, TipoReporte
from app.backend.seguridad import TODOS, requiere_rol

router = APIRouter(prefix="/reportes", tags=["Reportes"], dependencies=[Depends(requiere_rol(*TODOS))])


@router.get("/{tipo}", summary="Exportar resultados (pdf, csv o geojson)")
def generar_reporte(tipo: TipoReporte):
    """Descarga el reporte. Como exige token, el frontend debe pedirlo con `fetch` y guardar el
    resultado como archivo; un enlace `<a href>` normal no envía la cabecera Authorization."""
    if tipo == TipoReporte.csv:
        return Response(
            servicios.reporte_csv(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="siat-pamplona.csv"'},
        )
    if tipo == TipoReporte.geojson:
        # Se pasa por el esquema para que el archivo lleve los "type" de GeoJSON y QGIS lo abra.
        coleccion = ColeccionUnidades(**servicios.coleccion_unidades()).model_dump(mode="json")
        return Response(
            json.dumps(coleccion, ensure_ascii=False),
            media_type="application/geo+json",
            headers={"Content-Disposition": 'attachment; filename="siat-pamplona.geojson"'},
        )
    # TODO: generar el PDF con WeasyPrint (mapa, métricas y ficha) cuando el prototipo lo necesite.
    raise HTTPException(501, "El reporte PDF aún no está implementado")
