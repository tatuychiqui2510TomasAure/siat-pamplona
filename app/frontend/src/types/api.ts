export type Clase = "Baja" | "Media" | "Alta";
export type Rol = "admin" | "analista" | "consulta";
export type Probabilidades = Record<Clase, number>;

// --- Autenticación ---
export interface LoginIn {
  correo: string;
  clave: string;
}

export interface TokenOut {
  access_token: string;
  token_type: "bearer";
  rol: Rol;
  nombre: string;
  expira_en_min: number;
}

// --- GeoJSON (EPSG:4326) ---
export interface PoligonoGeoJSON {
  type: "Polygon";
  coordinates: number[][][];
}

export interface PuntoGeoJSON {
  type: "Point";
  coordinates: [number, number];
}

// --- Unidades ---
export interface PropiedadesUnidad {
  id: number;
  codigo: string;
  nombre: string;
  cuenca: string;
  clase_predicha: Clase;
  probabilidades: Probabilidades;
  prob_alta: number;
  clase_manual: Clase;
  indice_manual: number;
  modelo_version: string;
}

export interface FeatureUnidad {
  type: "Feature";
  id: number;
  geometry: PoligonoGeoJSON;
  properties: PropiedadesUnidad;
}

export interface MetaUnidades {
  total_unidades: number;
  unidades_alta: number;
  modelo_version: string;
  f1_macro: number;
  geometria_esquematica: boolean;
}

export interface ColeccionUnidades {
  type: "FeatureCollection";
  features: FeatureUnidad[];
  meta: MetaUnidades;
}

export interface AtributosMorfometricos {
  area_km2: number;
  perimetro_km: number;
  melton: number;
  razon_relieve: number;
  pendiente_media: number;
  gravelius: number;
  factor_forma: number;
  densidad_drenaje: number;
  coef_torrencialidad: number;
  long_cauce_km: number;
  tc_kirpich_min: number;
}

export interface AtributosAmbientales {
  precip_max_diaria_mm: number;
  cobertura_boscosa_pct: number;
}

export interface Prediccion {
  clase_predicha: Clase;
  probabilidades: Probabilidades;
  modelo_version: string;
}

export interface ContribucionShap {
  variable: string;
  etiqueta: string;
  shap: number;
}

export interface ExplicacionShap {
  clase_explicada: Clase;
  contribuciones: ContribucionShap[];
}

export interface MetodoManual {
  indice: number;
  clase: Clase;
}

export type TipoEvento = "avenida" | "creciente" | "remocion";

export interface EventoHistorico {
  id: number;
  unidad_id: number;
  tipo: TipoEvento;
  fecha: string;
  fuente: string;
  descripcion: string;
}

export interface FichaUnidad {
  id: number;
  codigo: string;
  nombre: string;
  cuenca: string;
  atributos: AtributosMorfometricos;
  ambientales: AtributosAmbientales;
  prediccion: Prediccion;
  shap: ExplicacionShap;
  metodo_manual: MetodoManual;
  eventos: EventoHistorico[];
}

export interface PropiedadesEvento {
  unidad_id: number;
  tipo: TipoEvento;
  fecha: string;
  fuente: string;
  descripcion: string;
}

export interface FeatureEvento {
  type: "Feature";
  id: number;
  geometry: PuntoGeoJSON;
  properties: PropiedadesEvento;
}

export interface ColeccionEventos {
  type: "FeatureCollection";
  features: FeatureEvento[];
}

// --- Carga de datos ---
export type TipoCarga = "unidades" | "dem" | "eventos" | "lluvia";
export type EstadoCarga = "pendiente" | "validando" | "completada" | "con_errores";

export interface CargaIniciada {
  id_tarea: number;
  estado: EstadoCarga;
}

export interface MensajeValidacion {
  codigo: string;
  mensaje: string;
}

export interface InformeValidacion {
  errores: MensajeValidacion[];
  advertencias: MensajeValidacion[];
  crs_destino: string;
}

export interface CargaOut {
  id: number;
  tipo: TipoCarga;
  archivo: string;
  tamano_bytes: number;
  estado: EstadoCarga;
  informe: InformeValidacion | null;
  fecha: string;
}

// --- Modelos ---
export type Algoritmo = "regresion_logistica" | "random_forest" | "xgboost";
export type Balanceo = "pesos_clase" | "smote";

export interface ModeloOut {
  id: number;
  algoritmo: Algoritmo;
  nombre: string;
  version: string;
  estado: "entrenando" | "listo";
  activo: boolean;
  fecha: string;
  f1_por_clase: Record<Clase, number>;
  f1_macro: number;
  auc: number;
  matriz_confusion: number[][];
  hiperparametros: Record<string, number | string>;
}

export interface EntrenamientoIn {
  algoritmos: Algoritmo[];
  semilla: number;
  balanceo: Balanceo;
  n_particiones: number;
}

export interface EntrenamientoOut {
  id_tarea: number;
  estado: "en_cola" | "entrenando" | "completada";
  modelos: number[];
}

export interface ActivacionOut {
  modelo: ModeloOut;
  predicciones_recalculadas: number;
}

export interface ImportanciaVariable {
  variable: string;
  etiqueta: string;
  peso_manual: number;
  shap_medio_normalizado: number;
}

// --- Simulación ---
export interface AtributosSimulacionParcial {
  pendiente_media?: number | null;
  melton?: number | null;
  densidad_drenaje?: number | null;
  precip_max_diaria_mm?: number | null;
  cobertura_boscosa_pct?: number | null;
}

export interface AtributosSimulacion {
  pendiente_media: number;
  melton: number;
  densidad_drenaje: number;
  precip_max_diaria_mm: number;
  cobertura_boscosa_pct: number;
}

export interface SimulacionIn {
  id_unidad: number | null;
  atributos: AtributosSimulacionParcial;
}

export interface ResultadoClase {
  clase_predicha: Clase;
  probabilidades: Probabilidades;
}

export interface SimulacionOut {
  id_unidad: number | null;
  modelo_version: string;
  atributos_usados: AtributosSimulacion;
  base: ResultadoClase | null;
  escenario: ResultadoClase;
  diferencia_puntos: Probabilidades | null;
}

// --- Agrupamiento ---
export interface GrupoCluster {
  grupo: number;
  n_unidades: number;
  prob_alta_media: number;
  area_media_km2: number;
  pendiente_media: number;
}

export interface UnidadCluster {
  id_unidad: number;
  grupo: number;
  es_anomalia: boolean;
}

export interface ClustersOut {
  algoritmo: string;
  k: number;
  silueta: number;
  grupos: GrupoCluster[];
  unidades: UnidadCluster[];
}

// --- Series de tiempo ---
export type Agregacion = "diaria" | "mensual";

export interface Estacion {
  codigo: string;
  nombre: string;
  fuente: string;
}

export interface PuntoPrecipitacion {
  fecha: string;
  valor_mm: number;
}

export interface ResumenSerie {
  n_puntos: number;
  total_mm: number;
  maximo_mm: number;
}

export interface SeriePrecipitacion {
  estacion: Estacion;
  agregacion: Agregacion;
  desde: string;
  hasta: string;
  serie: PuntoPrecipitacion[];
  resumen: ResumenSerie;
}

export type TipoReporte = "pdf" | "csv" | "geojson";
// --- Alerta por lluvia (el "cuándo") ---
export type NivelAlerta = "Verde" | "Amarillo" | "Naranja" | "Rojo";

export interface RangoLluvia {
  min: number;
  max: number;
  p99: number;
  maximo_registrado: number;
  promedio?: number;
  promedio_dia_lluvioso?: number;
  fecha_maximo?: string;
}

export interface ParametrosAlerta {
  fuente: string;
  rangos: { lluvia_24h_mm: RangoLluvia; lluvia_30d_mm: RangoLluvia };
  umbrales: Record<"Amarillo" | "Naranja" | "Rojo", number>;
  eventos_sobre_umbral: Record<"Amarillo" | "Naranja" | "Rojo", number>;
  niveles: NivelAlerta[];
  matriz: Record<Clase, NivelAlerta[]>;
}

export interface EvaluacionLluvia {
  fecha: string;
  probabilidad: number;
  nivel: NivelAlerta;
  lluvia_24h_mm: number;
  lluvia_72h_mm: number;
  lluvia_30d_mm: number;
  humedad_suelo_estimada: number;
}

export interface SimulacionLluviaOut {
  lluvia: EvaluacionLluvia;
  alerta_final: NivelAlerta | null;
}

export interface DiaPronostico {
  fecha: string;
  lluvia_mm: number;
  nivel_lluvia: NivelAlerta;
  alerta: NivelAlerta;
}

export interface UnidadMonitoreo {
  id_unidad: number;
  codigo: string;
  lat: number;
  lon: number;
  clase_susceptibilidad: Clase;
  lluvia_24h_mm: number;
  lluvia_72h_mm: number;
  lluvia_30d_mm: number;
  nivel_lluvia: NivelAlerta;
  alerta: NivelAlerta;
  peor_alerta_7d: NivelAlerta;
  fecha_peor: string;
  pronostico: DiaPronostico[];
}

export interface MonitoreoOut {
  fuente: string;
  centroides: string;
  actualizado: string;
  fecha: string;
  conteo_alerta_hoy: Record<NivelAlerta, number>;
  unidades: UnidadMonitoreo[];
}

// --- Reportes ciudadanos ---
export type TipoReporteCiudadano = "remocion" | "avenida" | "creciente";
export type EstadoReporte = "pendiente_revision" | "aprobado" | "rechazado";

export interface ReporteCiudadanoIn {
  tipo: TipoReporteCiudadano;
  fecha_evento: string;
  lat: number;
  lon: number;
  descripcion?: string | null;
  contacto?: string | null;
}

export interface CruceReporte {
  unidad: { codigo: string; clase_predicha: Clase; atributos: Record<string, number | string> };
  lluvia: (EvaluacionLluvia & { fuente: string }) | null;
  nota?: string;
}

export interface ReporteCiudadano {
  id: number;
  tipo: TipoReporteCiudadano;
  fecha_evento: string;
  descripcion: string | null;
  contacto?: string | null;
  lat: number;
  lon: number;
  unidad_id: number;
  estado: EstadoReporte;
  cruce: CruceReporte | null;
  fecha_reporte: string;
  fecha_revision: string | null;
  nota_revision: string | null;
  evento_id: number | null;
  fuente: "ciudadano" | "ambee";
  etiqueta_unidad?: Clase | null;
}

export interface ListaReportes {
  conteo: Record<EstadoReporte, number>;
  reportes: ReporteCiudadano[];
}

export interface ReentrenamientoOut {
  version: string;
  id_modelo: number;
  reportes_incluidos: number;
  etiquetas: Record<Clase, number>;
  f1_macro: number;
  auc: number | null;
  recall_alta: number;
  modelo_base: { version: string; f1_macro: number; auc: number };
}

export interface ImportacionAmbee {
  recibidos: number;
  nuevos: number;
  ya_importados: number;
  fuera_del_area: number;
  tipo_no_aplica: number;
}
