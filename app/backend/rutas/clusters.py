"""GET /api/clusters"""
from fastapi import APIRouter, Depends

from app.backend import servicios
from app.backend.esquemas import ClustersOut
from app.backend.seguridad import SOLO_ANALISTA, requiere_rol

router = APIRouter(prefix="/clusters", tags=["Agrupamiento"], dependencies=[Depends(requiere_rol(*SOLO_ANALISTA))])


@router.get("", response_model=ClustersOut, summary="Grupos y unidades anómalas")
def obtener_clusters():
    """Grupos de unidades con perfil morfométrico parecido y las que se marcan como anomalías (RF-10)."""
    return servicios.clusters()
