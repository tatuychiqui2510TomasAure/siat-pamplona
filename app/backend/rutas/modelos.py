"""/api/modelos: lista, entrenamiento, activación e importancia de variables (vista Modelos)."""
from fastapi import APIRouter, Depends, status

from app.backend import servicios
from app.backend.esquemas import ActivacionOut, EntrenamientoIn, EntrenamientoOut, ImportanciaVariable, ModeloOut
from app.backend.seguridad import SOLO_ANALISTA, requiere_rol

router = APIRouter(prefix="/modelos", tags=["Modelos"])
solo_analista = [Depends(requiere_rol(*SOLO_ANALISTA))]


@router.get("", response_model=list[ModeloOut], summary="Modelos entrenados y sus métricas")
def listar_modelos():
    return servicios.listar_modelos()


@router.post(
    "/entrenar",
    response_model=EntrenamientoOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Lanzar un entrenamiento",
    dependencies=solo_analista,
)
def entrenar(entrada: EntrenamientoIn):
    """Entrena los algoritmos indicados con validación cruzada espacial (GroupKFold por microcuenca).

    Los modelos nuevos aparecen en GET /api/modelos. En demo quedan listos al instante; con el
    entrenamiento real la respuesta será `en_cola` y habrá que consultar la lista hasta que
    el estado del modelo sea `listo`.
    """
    return servicios.entrenar_modelos(entrada.algoritmos, entrada.semilla, entrada.balanceo.value, entrada.n_particiones)


@router.put("/{id_modelo}/activar", response_model=ActivacionOut, summary="Activar un modelo", dependencies=solo_analista)
def activar(id_modelo: int):
    """Deja activo el modelo elegido y recalcula las predicciones de todas las unidades."""
    return servicios.activar_modelo(id_modelo)


@router.get(
    "/{id_modelo}/importancia",
    response_model=list[ImportanciaVariable],
    summary="Importancia aprendida frente al peso manual",
)
def importancia(id_modelo: int):
    """Importancia SHAP global de cada variable frente al peso del método manual (RF-09, RF-11).
    No está en la Tabla 5 del informe."""
    return servicios.importancia_variables(id_modelo)
