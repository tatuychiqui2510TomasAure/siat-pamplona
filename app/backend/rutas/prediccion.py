"""POST /api/prediccion/simular (vista Simulador)."""
from fastapi import APIRouter

from app.backend import servicios
from app.backend.esquemas import SimulacionIn, SimulacionOut

router = APIRouter(prefix="/prediccion", tags=["Predicción"])


@router.post("/simular", response_model=SimulacionOut, summary="Simular un escenario")
def simular(entrada: SimulacionIn):
    """Recalcula la predicción con los atributos modificados (RF-07, RF-12).

    - Con `id_unidad`: se parte de los atributos de esa unidad y solo se envían los que cambian;
      la respuesta incluye el escenario base y la diferencia en puntos porcentuales.
    - Sin `id_unidad`: unidad nueva (formulario del analista); se envían los cinco atributos.

    Nada de esto modifica los datos guardados.
    """
    return servicios.simular(entrada.id_unidad, entrada.atributos.model_dump(exclude_none=True))
