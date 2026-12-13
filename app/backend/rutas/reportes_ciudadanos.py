"""/api/reportes-ciudadanos: la ciudadanía reporta, el analista revisa y reentrena."""
import datetime as dt
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.backend import reportes_ciudadanos as rc
from app.backend.seguridad import SOLO_ANALISTA, requiere_rol

router = APIRouter(prefix="/reportes-ciudadanos", tags=["Reportes ciudadanos"])
analista = requiere_rol(*SOLO_ANALISTA)


class ReporteIn(BaseModel):
    tipo: Literal["remocion", "avenida", "creciente"] = Field(..., description="remocion = derrumbe o deslizamiento")
    fecha_evento: dt.date
    lat: float = Field(..., ge=7.0, le=7.7)
    lon: float = Field(..., ge=-73.0, le=-72.3)
    descripcion: str | None = Field(None, max_length=1000)
    contacto: str | None = Field(None, max_length=120, description="Opcional, solo lo ve el analista")


class RevisionIn(BaseModel):
    nota: str | None = Field(None, max_length=500)


@router.post("", status_code=201, summary="Reportar un derrumbe o creciente (público)")
def reportar(entrada: ReporteIn):
    """Queda en `pendiente_revision`. No entra al modelo hasta que un analista lo apruebe."""
    return rc.crear(entrada.tipo, entrada.fecha_evento, entrada.lat, entrada.lon, entrada.descripcion,
                    entrada.contacto)


@router.get("", summary="Reportes para revisar (analista)")
def listar(estado: Literal["pendiente_revision", "aprobado", "rechazado"] | None = None, _=Depends(analista)):
    return {"conteo": rc.conteo(), "reportes": rc.listar(estado)}


@router.post("/{id_reporte}/aprobar", summary="Aprobar: se vuelve evento y cambia la etiqueta (analista)")
def aprobar(id_reporte: int, entrada: RevisionIn | None = None, usuario: dict = Depends(analista)):
    return rc.revisar(id_reporte, True, usuario["correo"], entrada.nota if entrada else None)


@router.post("/{id_reporte}/rechazar", summary="Rechazar (analista)")
def rechazar(id_reporte: int, entrada: RevisionIn | None = None, usuario: dict = Depends(analista)):
    return rc.revisar(id_reporte, False, usuario["correo"], entrada.nota if entrada else None)


@router.post("/importar-ambee", summary="Traer eventos recientes de Ambee a la cola de revisión (analista)")
def importar_ambee(dias: int = 29, _=Depends(analista)):
    """Usa la API gratuita de desastres de Ambee (llave AMBEE_API_KEY en .env). Los eventos que caen en el
    área de estudio quedan como pendientes con fuente 'ambee'; no se importan dos veces."""
    return rc.importar_ambee(min(max(dias, 1), 29))


@router.post("/reentrenar", summary="Reentrenar con los reportes aprobados y guardar una versión nueva (analista)")
def reentrenar(usuario: dict = Depends(analista)):
    """Entrena el mismo algoritmo del modelo final con dataset_v2 + eventos aprobados y lo guarda como
    models/modelo_v2.<n>.joblib (nunca sobrescribe). El modelo activo no cambia: compare las métricas
    en la vista Modelos y decida."""
    from app.backend import servicios
    from src.modelo.reentrenar import reentrenar as correr

    with rc._conectar() as con, con.cursor() as cur:
        meta = correr(cur, rc._id_usuario(cur, usuario["correo"]))
        con.commit()

    m = meta["metricas"]
    servicios.registrar_modelo({
        "id": meta["id_modelo"], "algoritmo": meta["algoritmo"],
        "nombre": f"Random Forest {meta['version']} (con {meta['reportes_incluidos']} reportes)",
        "version": meta["version"], "estado": "listo", "activo": False, "fecha": meta["fecha"],
        "ruta": meta["ruta"],
        "f1": [m["f1_por_clase"][c] for c in ("Baja", "Media", "Alta")], "f1_macro": m["f1_macro"], "auc": m["auc"],
        "matriz": m["matriz_confusion"]["valores"],
        "hiperparametros": {"balanceo": meta["balanceo"], "reportes_incluidos": meta["reportes_incluidos"]},
    })
    return {
        "version": meta["version"], "id_modelo": meta["id_modelo"], "reportes_incluidos": meta["reportes_incluidos"],
        "etiquetas": meta["etiquetas"], "f1_macro": m["f1_macro"], "auc": m["auc"], "recall_alta": m["recall_alta"],
        "modelo_base": meta["modelo_base"],
    }
