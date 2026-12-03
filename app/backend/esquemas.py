"""Esquemas (Pydantic) de la API: es el contrato de datos entre backend y frontend.

FastAPI los usa para validar lo que llega, para filtrar lo que sale y para generar
la documentación automática en /docs (OpenAPI). Los nombres de los atributos siguen
la Tabla 7 del informe (modelo de base de datos).
"""
from datetime import date, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------- tipos base
class Clase(str, Enum):
    baja = "Baja"
    media = "Media"
    alta = "Alta"


class Rol(str, Enum):
    admin = "admin"
    analista = "analista"
    consulta = "consulta"


# Probabilidad por clase. En JSON las llaves son "Baja", "Media" y "Alta", así que el
# frontend puede leer probabilidades[clase_predicha] directamente.
Probabilidades = dict[Clase, float]


# ---------------------------------------------------------------- autenticación
class LoginIn(BaseModel):
    correo: str = Field(min_length=3)
    clave: str = Field(min_length=1)


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    rol: Rol
    nombre: str
    expira_en_min: int


# ---------------------------------------------------------------- GeoJSON (EPSG:4326)
class PoligonoGeoJSON(BaseModel):
    type: Literal["Polygon"] = "Polygon"
    coordinates: list[list[list[float]]]  # [[ [lon, lat], ... ]]


class PuntoGeoJSON(BaseModel):
    type: Literal["Point"] = "Point"
    coordinates: list[float]  # [lon, lat]


# ---------------------------------------------------------------- unidades
class PropiedadesUnidad(BaseModel):
    id: int
    codigo: str
    nombre: str
    cuenca: str
    clase_predicha: Clase
    probabilidades: Probabilidades
    prob_alta: float
    clase_manual: Clase
    indice_manual: float
    modelo_version: str


class FeatureUnidad(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: int
    geometry: PoligonoGeoJSON
    properties: PropiedadesUnidad


class MetaUnidades(BaseModel):
    """Resumen para los indicadores de la vista Mapa (se calcula sobre las unidades devueltas)."""

    total_unidades: int
    unidades_alta: int
    modelo_version: str
    f1_macro: float
    geometria_esquematica: bool = Field(
        description="True mientras las geometrías sean dibujos de ejemplo y no las reales de PostGIS."
    )


class ColeccionUnidades(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[FeatureUnidad]
    meta: MetaUnidades


class AtributosMorfometricos(BaseModel):
    area_km2: float
    perimetro_km: float
    melton: float = Field(description="Índice de Melton")
    razon_relieve: float
    pendiente_media: float = Field(description="Pendiente media de la cuenca, en %")
    gravelius: float = Field(description="Coeficiente de compacidad (Kc)")
    factor_forma: float = Field(description="Factor de forma de Horton (Rf)")
    densidad_drenaje: float = Field(description="km/km²")
    coef_torrencialidad: float
    long_cauce_km: float = Field(description="Longitud del cauce principal")
    tc_kirpich_min: float = Field(description="Tiempo de concentración de Kirpich, en minutos")


class AtributosAmbientales(BaseModel):
    precip_max_diaria_mm: float
    cobertura_boscosa_pct: float


class Prediccion(BaseModel):
    clase_predicha: Clase
    probabilidades: Probabilidades
    modelo_version: str


class ContribucionShap(BaseModel):
    variable: str
    etiqueta: str
    shap: float = Field(description="Positivo: aumenta la probabilidad de la clase explicada. Negativo: la reduce.")


class ExplicacionShap(BaseModel):
    clase_explicada: Clase
    contribuciones: list[ContribucionShap] = Field(description="Ordenadas de mayor a menor aporte absoluto.")


class MetodoManual(BaseModel):
    indice: float
    clase: Clase


class TipoEvento(str, Enum):
    avenida = "avenida"
    creciente = "creciente"
    remocion = "remocion"


class EventoHistorico(BaseModel):
    id: int
    unidad_id: int
    tipo: TipoEvento
    fecha: str = Field(description="AAAA o AAAA-MM: el inventario no siempre trae el día.")
    fuente: str
    descripcion: str


class FichaUnidad(BaseModel):
    id: int
    codigo: str
    nombre: str
    cuenca: str
    atributos: AtributosMorfometricos
    ambientales: AtributosAmbientales
    prediccion: Prediccion
    shap: ExplicacionShap
    metodo_manual: MetodoManual
    eventos: list[EventoHistorico]


class PropiedadesEvento(BaseModel):
    unidad_id: int
    tipo: TipoEvento
    fecha: str
    fuente: str
    descripcion: str


class FeatureEvento(BaseModel):
    type: Literal["Feature"] = "Feature"
    id: int
    geometry: PuntoGeoJSON
    properties: PropiedadesEvento


class ColeccionEventos(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[FeatureEvento]


# ---------------------------------------------------------------- carga de datos
class TipoCarga(str, Enum):
    unidades = "unidades"
    dem = "dem"
    eventos = "eventos"
    lluvia = "lluvia"


class EstadoCarga(str, Enum):
    pendiente = "pendiente"
    validando = "validando"
    completada = "completada"
    con_errores = "con_errores"


class CargaIniciada(BaseModel):
    id_tarea: int
    estado: EstadoCarga


class MensajeValidacion(BaseModel):
    codigo: str
    mensaje: str


class InformeValidacion(BaseModel):
    errores: list[MensajeValidacion]
    advertencias: list[MensajeValidacion]
    crs_destino: str = "EPSG:9377"


class CargaOut(BaseModel):
    id: int
    tipo: TipoCarga
    archivo: str
    tamano_bytes: int
    estado: EstadoCarga
    informe: InformeValidacion | None = Field(None, description="Solo viene cuando la validación terminó.")
    fecha: datetime


# ---------------------------------------------------------------- modelos
class Algoritmo(str, Enum):
    regresion_logistica = "regresion_logistica"
    random_forest = "random_forest"
    xgboost = "xgboost"


class Balanceo(str, Enum):
    pesos_clase = "pesos_clase"
    smote = "smote"


class ModeloOut(BaseModel):
    id: int
    algoritmo: Algoritmo
    nombre: str
    version: str
    estado: Literal["entrenando", "listo"]
    activo: bool
    fecha: datetime
    f1_por_clase: dict[Clase, float]
    f1_macro: float
    auc: float
    matriz_confusion: list[list[int]] = Field(
        description="Filas: clase real. Columnas: clase predicha. Orden: Baja, Media, Alta."
    )
    hiperparametros: dict[str, float | int | str]


class EntrenamientoIn(BaseModel):
    algoritmos: list[Algoritmo] = Field(min_length=1)
    semilla: int = 42
    balanceo: Balanceo = Balanceo.pesos_clase
    n_particiones: int = Field(5, ge=2, le=10, description="Particiones de GroupKFold por microcuenca.")


class EntrenamientoOut(BaseModel):
    id_tarea: int
    estado: Literal["en_cola", "entrenando", "completada"]
    modelos: list[int] = Field(description="Ids de los modelos creados; se consultan en GET /api/modelos.")


class ActivacionOut(BaseModel):
    modelo: ModeloOut
    predicciones_recalculadas: int


class ImportanciaVariable(BaseModel):
    variable: str
    etiqueta: str
    peso_manual: float = Field(description="Peso del método de ponderación manual (suma 1).")
    shap_medio_normalizado: float = Field(description="Importancia global aprendida por el modelo.")


# ---------------------------------------------------------------- simulación
class AtributosSimulacionParcial(BaseModel):
    """Atributos que el usuario puede modificar. Todos son opcionales si se indica id_unidad."""

    pendiente_media: float | None = Field(None, ge=0, le=100, description="%")
    melton: float | None = Field(None, ge=0, le=5)
    densidad_drenaje: float | None = Field(None, ge=0, le=10, description="km/km²")
    precip_max_diaria_mm: float | None = Field(None, ge=0, le=500)
    cobertura_boscosa_pct: float | None = Field(None, ge=0, le=100)


class AtributosSimulacion(BaseModel):
    pendiente_media: float
    melton: float
    densidad_drenaje: float
    precip_max_diaria_mm: float
    cobertura_boscosa_pct: float


class SimulacionIn(BaseModel):
    id_unidad: int | None = Field(
        None, description="Unidad de partida. Sin ella se debe enviar el conjunto completo de atributos."
    )
    atributos: AtributosSimulacionParcial


class ResultadoClase(BaseModel):
    clase_predicha: Clase
    probabilidades: Probabilidades


class SimulacionOut(BaseModel):
    id_unidad: int | None
    modelo_version: str
    atributos_usados: AtributosSimulacion
    base: ResultadoClase | None = Field(None, description="Escenario sin modificar (solo si hay id_unidad).")
    escenario: ResultadoClase
    diferencia_puntos: Probabilidades | None = Field(
        None, description="Escenario menos base, en puntos porcentuales."
    )


# ---------------------------------------------------------------- agrupamiento
class GrupoCluster(BaseModel):
    grupo: int
    n_unidades: int
    prob_alta_media: float
    area_media_km2: float
    pendiente_media: float


class UnidadCluster(BaseModel):
    id_unidad: int
    grupo: int
    es_anomalia: bool


class ClustersOut(BaseModel):
    algoritmo: str
    k: int
    silueta: float
    grupos: list[GrupoCluster]
    unidades: list[UnidadCluster]


# ---------------------------------------------------------------- series de tiempo
class Agregacion(str, Enum):
    diaria = "diaria"
    mensual = "mensual"


class Estacion(BaseModel):
    codigo: str
    nombre: str
    fuente: str


class PuntoPrecipitacion(BaseModel):
    fecha: str = Field(description="AAAA-MM-DD en serie diaria; AAAA-MM en serie mensual.")
    valor_mm: float


class ResumenSerie(BaseModel):
    n_puntos: int
    total_mm: float
    maximo_mm: float


class SeriePrecipitacion(BaseModel):
    estacion: Estacion
    agregacion: Agregacion
    desde: date
    hasta: date
    serie: list[PuntoPrecipitacion]
    resumen: ResumenSerie


# ---------------------------------------------------------------- reportes
class TipoReporte(str, Enum):
    pdf = "pdf"
    csv = "csv"
    geojson = "geojson"
