"""GET /api/clusters"""
from fastapi import APIRouter

from app.backend import servicios
from app.backend.esquemas import ClustersOut

router = APIRouter(prefix="/clusters", tags=["Agrupamiento"])


@router.get("", response_model=ClustersOut, summary="Grupos y unidades anómalas")
def obtener_clusters():
    """Grupos de unidades con perfil morfométrico parecido y las que se marcan como anomalías (RF-10)."""
    return servicios.clusters()
