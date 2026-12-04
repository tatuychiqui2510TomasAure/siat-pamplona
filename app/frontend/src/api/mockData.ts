import type {
  CargaOut,
  ClustersOut,
  ColeccionEventos,
  ColeccionUnidades,
  FichaUnidad,
  ImportanciaVariable,
  ModeloOut,
  SeriePrecipitacion,
} from "../types/api";

export const MOCK_UNIDADES: ColeccionUnidades = {
  type: "FeatureCollection",
  meta: {
    total_unidades: 9,
    unidades_alta: 2,
    modelo_version: "XGBoost v1.2",
    f1_macro: 0.71,
    geometria_esquematica: true,
  },
  features: [
    {
      type: "Feature",
      id: 2,
      geometry: {
        type: "Polygon",
        coordinates: [[[-72.648, 7.372], [-72.639, 7.376], [-72.635, 7.369], [-72.643, 7.364], [-72.648, 7.372]]],
      },
      properties: {
        id: 2,
        codigo: "MC-02",
        nombre: "Microcuenca 2 · La Piñuela",
        cuenca: "Subcuenca Monteadentro",
        clase_predicha: "Alta",
        probabilidades: { Baja: 0.04, Media: 0.18, Alta: 0.78 },
        prob_alta: 0.78,
        clase_manual: "Media",
        indice_manual: 2.4,
        modelo_version: "XGBoost v1.2",
      },
    },
    {
      type: "Feature",
      id: 7,
      geometry: {
        type: "Polygon",
        coordinates: [[[-72.639, 7.376], [-72.631, 7.381], [-72.627, 7.373], [-72.635, 7.369], [-72.639, 7.376]]],
      },
      properties: {
        id: 7,
        codigo: "MC-07",
        nombre: "Microcuenca 7 · El Volcán",
        cuenca: "Subcuenca Monteadentro",
        clase_predicha: "Alta",
        probabilidades: { Baja: 0.11, Media: 0.28, Alta: 0.61 },
        prob_alta: 0.61,
        clase_manual: "Media",
        indice_manual: 2.32,
        modelo_version: "XGBoost v1.2",
      },
    },
    {
      type: "Feature",
      id: 1,
      geometry: {
        type: "Polygon",
        coordinates: [[[-72.656, 7.368], [-72.648, 7.372], [-72.643, 7.364], [-72.651, 7.361], [-72.656, 7.368]]],
      },
      properties: {
        id: 1,
        codigo: "MC-01",
        nombre: "Microcuenca 1 · El Rosal",
        cuenca: "Subcuenca Monteadentro",
        clase_predicha: "Media",
        probabilidades: { Baja: 0.19, Media: 0.46, Alta: 0.35 },
        prob_alta: 0.35,
        clase_manual: "Media",
        indice_manual: 2.18,
        modelo_version: "XGBoost v1.2",
      },
    },
    {
      type: "Feature",
      id: 8,
      geometry: {
        type: "Polygon",
        coordinates: [[[-72.631, 7.381], [-72.622, 7.382], [-72.621, 7.374], [-72.627, 7.373], [-72.631, 7.381]]],
      },
      properties: {
        id: 8,
        codigo: "MC-08",
        nombre: "Microcuenca 8 · Navarro",
        cuenca: "Subcuenca Monteadentro",
        clase_predicha: "Media",
        probabilidades: { Baja: 0.23, Media: 0.51, Alta: 0.26 },
        prob_alta: 0.26,
        clase_manual: "Media",
        indice_manual: 2.14,
        modelo_version: "XGBoost v1.2",
      },
    },
    {
      type: "Feature",
      id: 5,
      geometry: {
        type: "Polygon",
        coordinates: [[[-72.651, 7.361], [-72.643, 7.364], [-72.641, 7.356], [-72.65, 7.354], [-72.651, 7.361]]],
      },
      properties: {
        id: 5,
        codigo: "MC-05",
        nombre: "Microcuenca 5 · El Escorial",
        cuenca: "Subcuenca Monteadentro",
        clase_predicha: "Media",
        probabilidades: { Baja: 0.26, Media: 0.53, Alta: 0.21 },
        prob_alta: 0.21,
        clase_manual: "Media",
        indice_manual: 2.09,
        modelo_version: "XGBoost v1.2",
      },
    },
    {
      type: "Feature",
      id: 0,
      geometry: {
        type: "Polygon",
        coordinates: [[[-72.635, 7.369], [-72.627, 7.373], [-72.625, 7.365], [-72.634, 7.362], [-72.635, 7.369]]],
      },
      properties: {
        id: 0,
        codigo: "MC-00",
        nombre: "Microcuenca 0 · El Buque",
        cuenca: "Subcuenca Monteadentro",
        clase_predicha: "Media",
        probabilidades: { Baja: 0.32, Media: 0.48, Alta: 0.2 },
        prob_alta: 0.2,
        clase_manual: "Media",
        indice_manual: 2.04,
        modelo_version: "XGBoost v1.2",
      },
    },
    {
      type: "Feature",
      id: 3,
      geometry: {
        type: "Polygon",
        coordinates: [[[-72.662, 7.363], [-72.656, 7.368], [-72.651, 7.361], [-72.658, 7.357], [-72.662, 7.363]]],
      },
      properties: {
        id: 3,
        codigo: "MC-03",
        nombre: "Microcuenca 3 · Casco Urbano Norte",
        cuenca: "Subcuenca Monteadentro",
        clase_predicha: "Baja",
        probabilidades: { Baja: 0.68, Media: 0.22, Alta: 0.1 },
        prob_alta: 0.1,
        clase_manual: "Media",
        indice_manual: 1.98,
        modelo_version: "XGBoost v1.2",
      },
    },
    {
      type: "Feature",
      id: 6,
      geometry: {
        type: "Polygon",
        coordinates: [[[-72.643, 7.364], [-72.634, 7.362], [-72.633, 7.355], [-72.641, 7.356], [-72.643, 7.364]]],
      },
      properties: {
        id: 6,
        codigo: "MC-06",
        nombre: "Microcuenca 6 · Jurado",
        cuenca: "Subcuenca Monteadentro",
        clase_predicha: "Baja",
        probabilidades: { Baja: 0.72, Media: 0.19, Alta: 0.09 },
        prob_alta: 0.09,
        clase_manual: "Media",
        indice_manual: 1.97,
        modelo_version: "XGBoost v1.2",
      },
    },
    {
      type: "Feature",
      id: 4,
      geometry: {
        type: "Polygon",
        coordinates: [[[-72.658, 7.357], [-72.651, 7.361], [-72.65, 7.354], [-72.657, 7.352], [-72.658, 7.357]]],
      },
      properties: {
        id: 4,
        codigo: "MC-04",
        nombre: "Microcuenca 4 · Chíchira",
        cuenca: "Subcuenca Monteadentro",
        clase_predicha: "Baja",
        probabilidades: { Baja: 0.77, Media: 0.15, Alta: 0.08 },
        prob_alta: 0.08,
        clase_manual: "Media",
        indice_manual: 1.96,
        modelo_version: "XGBoost v1.2",
      },
    },
  ],
};

export const MOCK_EVENTOS: ColeccionEventos = {
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      id: 101,
      geometry: { type: "Point", coordinates: [-72.642, 7.371] },
      properties: {
        unidad_id: 2,
        tipo: "creciente",
        fecha: "2011",
        fuente: "SIT-NORTE",
        descripcion: "Creciente súbita de la quebrada La Piñuela con afectación vial.",
      },
    },
    {
      type: "Feature",
      id: 102,
      geometry: { type: "Point", coordinates: [-72.64, 7.368] },
      properties: {
        unidad_id: 2,
        tipo: "remocion",
        fecha: "2025-09",
        fuente: "Alcaldía de Pamplona",
        descripcion: "Remoción en masa en la ladera norte con aporte de sedimentos al cauce.",
      },
    },
    {
      type: "Feature",
      id: 103,
      geometry: { type: "Point", coordinates: [-72.644, 7.366] },
      properties: {
        unidad_id: 2,
        tipo: "avenida",
        fecha: "2026-04",
        fuente: "Unidad de Gestión del Riesgo",
        descripcion: "Avenida torrencial con arrastre de material rocoso hacia zona urbana.",
      },
    },
    {
      type: "Feature",
      id: 104,
      geometry: { type: "Point", coordinates: [-72.633, 7.375] },
      properties: {
        unidad_id: 7,
        tipo: "avenida",
        fecha: "2024-11",
        fuente: "SGC · CORPONOR",
        descripcion: "Flujo torrencial en cabecera de la microcuenca El Volcán.",
      },
    },
    {
      type: "Feature",
      id: 105,
      geometry: { type: "Point", coordinates: [-72.646, 7.359] },
      properties: {
        unidad_id: 5,
        tipo: "creciente",
        fecha: "2022-05",
        fuente: "SIT-NORTE",
        descripcion: "Creciente súbita asociada a lluvia convectiva intensa.",
      },
    },
  ],
};

export const MOCK_FICHAS: Record<number, FichaUnidad> = {
  2: {
    id: 2,
    codigo: "MC-02",
    nombre: "Microcuenca 2 · La Piñuela",
    cuenca: "Subcuenca Monteadentro",
    atributos: {
      area_km2: 1.51,
      perimetro_km: 5.84,
      melton: 0.98,
      razon_relieve: 0.58,
      pendiente_media: 47.5,
      gravelius: 1.41,
      factor_forma: 0.19,
      densidad_drenaje: 2.17,
      coef_torrencialidad: 0.66,
      long_cauce_km: 1.39,
      tc_kirpich_min: 6.35,
    },
    ambientales: {
      precip_max_diaria_mm: 118.4,
      cobertura_boscosa_pct: 28.0,
    },
    prediccion: {
      clase_predicha: "Alta",
      probabilidades: { Baja: 0.04, Media: 0.18, Alta: 0.78 },
      modelo_version: "XGBoost v1.2",
    },
    shap: {
      clase_explicada: "Alta",
      contribuciones: [
        { variable: "melton", etiqueta: "Índice de Melton", shap: 0.17 },
        { variable: "pendiente_media", etiqueta: "Pendiente media (%)", shap: 0.12 },
        { variable: "razon_relieve", etiqueta: "Razón de relieve", shap: 0.09 },
        { variable: "cobertura_boscosa_pct", etiqueta: "Cobertura boscosa (%)", shap: -0.08 },
        { variable: "densidad_drenaje", etiqueta: "Densidad de drenaje", shap: 0.07 },
        { variable: "precip_max_diaria_mm", etiqueta: "Precip. máx. diaria (mm)", shap: 0.05 },
        { variable: "factor_forma", etiqueta: "Factor de forma (Rf)", shap: -0.03 },
        { variable: "tc_kirpich_min", etiqueta: "Tiempo de concentración", shap: 0.02 },
      ],
    },
    metodo_manual: { indice: 2.4, clase: "Media" },
    eventos: MOCK_EVENTOS.features
      .filter((e) => e.properties.unidad_id === 2)
      .map((e) => ({ id: e.id, ...e.properties })),
  },
};

// Genera fichas coherentes para las demás 8 microcuencas
for (const f of MOCK_UNIDADES.features) {
  if (!MOCK_FICHAS[f.id]) {
    const p = f.properties;
    const isAlta = p.clase_predicha === "Alta";
    const isBaja = p.clase_predicha === "Baja";
    MOCK_FICHAS[f.id] = {
      id: f.id,
      codigo: p.codigo,
      nombre: p.nombre,
      cuenca: p.cuenca,
      atributos: {
        area_km2: Number((0.96 + (f.id % 5) * 0.11).toFixed(2)),
        perimetro_km: Number((4.2 + (f.id % 4) * 0.45).toFixed(2)),
        melton: isAlta ? 0.91 : isBaja ? 0.44 : 0.69,
        razon_relieve: isAlta ? 0.54 : isBaja ? 0.28 : 0.41,
        pendiente_media: isAlta ? 51.2 : isBaja ? 26.4 : 38.8,
        gravelius: Number((1.28 + (f.id % 3) * 0.08).toFixed(2)),
        factor_forma: Number((0.18 + (f.id % 4) * 0.04).toFixed(2)),
        densidad_drenaje: isAlta ? 2.24 : isBaja ? 1.32 : 1.78,
        coef_torrencialidad: isAlta ? 0.61 : isBaja ? 0.24 : 0.42,
        long_cauce_km: Number((1.12 + (f.id % 4) * 0.19).toFixed(2)),
        tc_kirpich_min: isAlta ? 7.1 : isBaja ? 16.4 : 11.2,
      },
      ambientales: {
        precip_max_diaria_mm: isAlta ? 112.0 : isBaja ? 78.5 : 96.0,
        cobertura_boscosa_pct: isAlta ? 31.0 : isBaja ? 68.0 : 46.0,
      },
      prediccion: {
        clase_predicha: p.clase_predicha,
        probabilidades: p.probabilidades,
        modelo_version: p.modelo_version,
      },
      shap: {
        clase_explicada: p.clase_predicha,
        contribuciones: [
          { variable: "melton", etiqueta: "Índice de Melton", shap: isBaja ? -0.14 : 0.13 },
          { variable: "pendiente_media", etiqueta: "Pendiente media (%)", shap: isBaja ? -0.11 : 0.09 },
          { variable: "cobertura_boscosa_pct", etiqueta: "Cobertura boscosa (%)", shap: isBaja ? 0.15 : -0.06 },
          { variable: "densidad_drenaje", etiqueta: "Densidad de drenaje", shap: isBaja ? -0.05 : 0.06 },
          { variable: "precip_max_diaria_mm", etiqueta: "Precip. máx. diaria (mm)", shap: 0.04 },
          { variable: "razon_relieve", etiqueta: "Razón de relieve", shap: isBaja ? -0.04 : 0.05 },
        ],
      },
      metodo_manual: { indice: p.indice_manual, clase: p.clase_manual },
      eventos: MOCK_EVENTOS.features
        .filter((e) => e.properties.unidad_id === f.id)
        .map((e) => ({ id: e.id, ...e.properties })),
    };
  }
}

export const MOCK_MODELOS: ModeloOut[] = [
  {
    id: 1,
    algoritmo: "regresion_logistica",
    nombre: "Regresión Logística",
    version: "v1.0",
    estado: "listo",
    activo: false,
    fecha: "2026-10-18T09:15:00Z",
    f1_por_clase: { Baja: 0.64, Media: 0.6, Alta: 0.50 },
    f1_macro: 0.58,
    auc: 0.74,
    matriz_confusion: [
      [2, 1, 0],
      [1, 3, 1],
      [0, 1, 0],
    ],
    hiperparametros: { C: 1.0, penalty: "l2", balanceo: "pesos_clase" },
  },
  {
    id: 2,
    algoritmo: "random_forest",
    nombre: "Random Forest",
    version: "v1.1",
    estado: "listo",
    activo: false,
    fecha: "2026-10-20T14:30:00Z",
    f1_por_clase: { Baja: 0.72, Media: 0.66, Alta: 0.66 },
    f1_macro: 0.68,
    auc: 0.82,
    matriz_confusion: [
      [3, 0, 0],
      [1, 3, 1],
      [0, 0, 1],
    ],
    hiperparametros: { n_estimators: 250, max_depth: 6, random_state: 42 },
  },
  {
    id: 3,
    algoritmo: "xgboost",
    nombre: "XGBoost",
    version: "v1.2",
    estado: "listo",
    activo: true,
    fecha: "2026-10-28T11:05:00Z",
    f1_por_clase: { Baja: 0.74, Media: 0.69, Alta: 0.70 },
    f1_macro: 0.71,
    auc: 0.85,
    matriz_confusion: [
      [3, 1, 0],
      [1, 3, 1],
      [0, 1, 3],
    ],
    hiperparametros: { n_estimators: 300, max_depth: 4, learning_rate: 0.05 },
  },
];

export const MOCK_IMPORTANCIA: ImportanciaVariable[] = [
  { variable: "melton", etiqueta: "Índice de Melton", peso_manual: 0.14, shap_medio_normalizado: 0.23 },
  { variable: "pendiente_media", etiqueta: "Pendiente media (%)", peso_manual: 0.18, shap_medio_normalizado: 0.2 },
  { variable: "densidad_drenaje", etiqueta: "Densidad de drenaje", peso_manual: 0.15, shap_medio_normalizado: 0.15 },
  { variable: "tc_kirpich_min", etiqueta: "Tiempo de concentración", peso_manual: 0.12, shap_medio_normalizado: 0.12 },
  { variable: "razon_relieve", etiqueta: "Razón de relieve", peso_manual: 0.13, shap_medio_normalizado: 0.1 },
  { variable: "gravelius", etiqueta: "Gravelius (Kc)", peso_manual: 0.1, shap_medio_normalizado: 0.08 },
  { variable: "coef_torrencialidad", etiqueta: "Coef. torrencialidad", peso_manual: 0.1, shap_medio_normalizado: 0.07 },
  { variable: "factor_forma", etiqueta: "Factor de forma (Rf)", peso_manual: 0.08, shap_medio_normalizado: 0.05 },
];

export const MOCK_CLUSTERS: ClustersOut = {
  algoritmo: "k-means",
  k: 3,
  silueta: 0.62,
  grupos: [
    { grupo: 0, n_unidades: 2, prob_alta_media: 0.695, area_media_km2: 1.45, pendiente_media: 49.3 },
    { grupo: 1, n_unidades: 4, prob_alta_media: 0.255, area_media_km2: 1.16, pendiente_media: 38.8 },
    { grupo: 2, n_unidades: 3, prob_alta_media: 0.09, area_media_km2: 1.08, pendiente_media: 26.4 },
  ],
  unidades: [
    { id_unidad: 2, grupo: 0, es_anomalia: false },
    { id_unidad: 7, grupo: 0, es_anomalia: false },
    { id_unidad: 1, grupo: 1, es_anomalia: false },
    { id_unidad: 8, grupo: 1, es_anomalia: false },
    { id_unidad: 5, grupo: 2, es_anomalia: true }, // Anomalía: morfometría moderada con evento registrado
    { id_unidad: 0, grupo: 1, es_anomalia: false },
    { id_unidad: 3, grupo: 2, es_anomalia: false },
    { id_unidad: 6, grupo: 2, es_anomalia: false },
    { id_unidad: 4, grupo: 2, es_anomalia: false },
  ],
};

export const MOCK_CARGAS: CargaOut[] = [
  {
    id: 101,
    tipo: "unidades",
    archivo: "unidades_monteadentro.geojson",
    tamano_bytes: 412800,
    estado: "completada",
    informe: { errores: [], advertencias: [], crs_destino: "EPSG:9377" },
    fecha: "2026-10-25T10:12:00Z",
  },
  {
    id: 102,
    tipo: "dem",
    archivo: "dem_corponor_5m.tif",
    tamano_bytes: 184520000,
    estado: "completada",
    informe: { errores: [], advertencias: [], crs_destino: "EPSG:9377" },
    fecha: "2026-10-25T10:18:00Z",
  },
  {
    id: 103,
    tipo: "eventos",
    archivo: "eventos_sitnorte.csv",
    tamano_bytes: 28400,
    estado: "con_errores",
    informe: {
      crs_destino: "EPSG:9377",
      errores: [
        { codigo: "GEO-01", mensaje: "Fila 8 (lat/lon nulas): Georreferenciar con la descripción del sitio." },
        { codigo: "GEO-01", mensaje: "Fila 14 (lat/lon nulas): Georreferenciar con la descripción del sitio." },
        { codigo: "GEO-01", mensaje: "Fila 21 (lat/lon nulas): Excluir del etiquetado espacial." },
      ],
      advertencias: [
        { codigo: "FEC-02", mensaje: "Fila 4: Fecha solo con año (2011). Se acepta con precisión anual." },
      ],
    },
    fecha: "2026-10-26T16:40:00Z",
  },
  {
    id: 104,
    tipo: "lluvia",
    archivo: "precip_ideam_16015030.csv",
    tamano_bytes: 615400,
    estado: "completada",
    informe: {
      crs_destino: "EPSG:9377",
      errores: [],
      advertencias: [{ codigo: "MIS-01", mensaje: "0.1 % de días faltantes imputados por media móvil mensual." }],
    },
    fecha: "2026-10-26T16:45:00Z",
  },
];

export const MOCK_SERIE_LLUVIA: SeriePrecipitacion = {
  estacion: {
    codigo: "16015030",
    nombre: "ISER Pamplona",
    fuente: "IDEAM · DHIME",
  },
  agregacion: "mensual",
  desde: "2025-11-01",
  hasta: "2026-10-31",
  serie: [
    { fecha: "2025-11", valor_mm: 132.4 },
    { fecha: "2025-12", valor_mm: 64.1 },
    { fecha: "2026-01", valor_mm: 38.2 },
    { fecha: "2026-02", valor_mm: 49.5 },
    { fecha: "2026-03", valor_mm: 92.8 },
    { fecha: "2026-04", valor_mm: 168.7 },
    { fecha: "2026-05", valor_mm: 154.0 },
    { fecha: "2026-06", valor_mm: 88.3 },
    { fecha: "2026-07", valor_mm: 71.2 },
    { fecha: "2026-08", valor_mm: 84.9 },
    { fecha: "2026-09", valor_mm: 118.4 },
    { fecha: "2026-10", valor_mm: 146.2 },
  ],
  resumen: { n_puntos: 12, total_mm: 1208.7, maximo_mm: 168.7 },
};