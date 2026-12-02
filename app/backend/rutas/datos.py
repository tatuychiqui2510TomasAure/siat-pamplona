"""POST /api/datos/carga y GET /api/datos/carga/{id} (vista Datos)."""
from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from app.backend import servicios
from app.backend.esquemas import CargaIniciada, CargaOut, TipoCarga
from app.backend.seguridad import SOLO_ANALISTA, requiere_rol

router = APIRouter(prefix="/datos", tags=["Carga de datos"], dependencies=[Depends(requiere_rol(*SOLO_ANALISTA))])


@router.post(
    "/carga",
    response_model=CargaIniciada,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Subir un archivo de entrada",
)
def cargar_archivo(tipo: TipoCarga = Form(...), archivo: UploadFile = File(...)):
    """Recibe un archivo (multipart/form-data) y devuelve el id de la tarea de validación.

    Campos del formulario: `tipo` (unidades, dem, eventos o lluvia) y `archivo`.
    La validación corre aparte: se consulta con GET /api/datos/carga/{id}.
    """
    return servicios.registrar_carga(tipo.value, archivo.filename, archivo.size or 0)


@router.get("/carga/{id_carga}", response_model=CargaOut, summary="Estado e informe de una carga")
def estado_carga(id_carga: int):
    """Estado de la validación (`pendiente`, `validando`, `completada` o `con_errores`).

    El `informe` aparece cuando la validación termina. Consultar cada segundo mientras `validando`.
    """
    return servicios.consultar_carga(id_carga)
