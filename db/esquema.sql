-- Base de datos de SIAT-Pamplona (PostgreSQL 15+ con PostGIS 3+).
-- Sigue la Tabla 7 del informe (sección 2.6, modelo de base de datos).
-- Geometrías en EPSG:9377 (MAGNA-SIRGAS Origen Nacional), como pide RF-03.
-- La API entrega GeoJSON en EPSG:4326 con ST_Transform.
--
-- Uso:  psql -d siat -f db/esquema.sql    (borra y vuelve a crear las tablas)

CREATE EXTENSION IF NOT EXISTS postgis;

-- Algunas versiones de PostGIS no traen EPSG:9377 (MAGNA-SIRGAS Origen Nacional) en
-- spatial_ref_sys, y sin él ST_Transform a 4326 falla. Se agrega si falta; requiere permiso
-- de escritura en spatial_ref_sys (superusuario). Si no lo hay, un superusuario debe correr
-- este mismo INSERT una vez.
DO $$
BEGIN
    INSERT INTO spatial_ref_sys (srid, auth_name, auth_srid, proj4text)
    VALUES (9377, 'EPSG', 9377,
            '+proj=tmerc +lat_0=4 +lon_0=-73 +k=0.9992 +x_0=5000000 +y_0=2000000 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs')
    ON CONFLICT (srid) DO NOTHING;
EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'Sin permiso para agregar EPSG:9377 a spatial_ref_sys; pídelo a un superusuario.';
END $$;

DROP TABLE IF EXISTS reporte_ciudadano, carga, cluster, prediccion, modelo, etiqueta, unidad_evento, evento_historico,
    precipitacion, estacion, atributo_ambiental, unidad_analisis, cuenca, usuario CASCADE;
DROP TYPE IF EXISTS estado_reporte, rol_usuario, clase_susceptibilidad, tipo_evento, estado_carga CASCADE;

CREATE TYPE rol_usuario AS ENUM ('admin', 'analista', 'consulta');
CREATE TYPE clase_susceptibilidad AS ENUM ('Baja', 'Media', 'Alta');
CREATE TYPE tipo_evento AS ENUM ('avenida', 'creciente', 'remocion');
CREATE TYPE estado_carga AS ENUM ('pendiente', 'validando', 'completada', 'con_errores');

CREATE TABLE usuario (
    id          serial PRIMARY KEY,
    nombre      varchar(120) NOT NULL,
    correo      varchar(160) NOT NULL UNIQUE,
    hash_clave  varchar(100) NOT NULL,           -- bcrypt (RNF-03)
    rol         rol_usuario NOT NULL,
    activo      boolean NOT NULL DEFAULT true
);

CREATE TABLE cuenca (
    id        serial PRIMARY KEY,
    nombre    varchar(120) NOT NULL UNIQUE,
    area_km2  numeric(10, 4),
    geom      geometry(MultiPolygon, 9377)
);

CREATE TABLE unidad_analisis (
    id                   integer PRIMARY KEY,     -- número del código (U0541 -> 541), el mismo de la API
    cuenca_id            integer NOT NULL REFERENCES cuenca (id),
    codigo               varchar(20) NOT NULL UNIQUE,
    apodo                varchar(80),
    grupo_validacion     integer,                 -- id_microcuenca del dataset (GroupKFold)
    en_monteadentro      boolean NOT NULL DEFAULT false,
    area_km2             numeric(10, 4),
    perimetro_km         numeric(10, 4),
    melton               numeric(10, 4),
    razon_relieve        numeric(10, 4),
    pendiente_media      numeric(8, 2),
    gravelius            numeric(10, 4),
    factor_forma         numeric(10, 4),
    densidad_drenaje     numeric(10, 4),
    coef_torrencialidad  numeric(10, 4),
    long_cauce_km        numeric(10, 4),
    tc_kirpich_min       numeric(10, 4),
    centroide_lat        numeric(9, 6),           -- WGS84, para consultar el clima (Open-Meteo)
    centroide_lon        numeric(9, 6),
    geom                 geometry(MultiPolygon, 9377) NOT NULL
);
CREATE INDEX unidad_geom_gist ON unidad_analisis USING gist (geom);

-- Variables no morfométricas de cada unidad (dataset_v2): las que el modelo usa además del terreno.
CREATE TABLE atributo_ambiental (
    unidad_id              integer PRIMARY KEY REFERENCES unidad_analisis (id) ON DELETE CASCADE,
    precip_max_diaria_mm   numeric(8, 2),
    cobertura              varchar(40),
    geologia               varchar(40),
    pct_bosque             numeric(6, 2),
    pct_pastos             numeric(6, 2),
    pct_cultivos           numeric(6, 2),
    pct_construido         numeric(6, 2),
    dist_via_m             numeric(10, 1),
    dist_via_principal_m   numeric(10, 1),
    densidad_vias_km_km2   numeric(10, 3),
    dist_urbano_m          numeric(10, 1),
    edificaciones_km2      numeric(10, 2),
    pendiente_p90_pct      numeric(8, 2),
    pct_ladera_fuerte      numeric(6, 2),
    relieve_m              numeric(10, 2)
);

CREATE TABLE estacion (
    id            serial PRIMARY KEY,
    codigo_ideam  varchar(20) NOT NULL UNIQUE,
    nombre        varchar(120) NOT NULL,
    geom          geometry(Point, 9377)
);

CREATE TABLE precipitacion (
    estacion_id  integer NOT NULL REFERENCES estacion (id) ON DELETE CASCADE,
    fecha        date NOT NULL,
    valor_mm     numeric(8, 2) NOT NULL,
    PRIMARY KEY (estacion_id, fecha)
);

CREATE TABLE evento_historico (
    id           serial PRIMARY KEY,
    tipo         tipo_evento NOT NULL,
    fecha        date,
    fuente       varchar(80) NOT NULL,
    magnitud     varchar(40),
    descripcion  text,
    geom         geometry(Point, 9377) NOT NULL
);
CREATE INDEX evento_geom_gist ON evento_historico USING gist (geom);

CREATE TABLE unidad_evento (
    unidad_id  integer NOT NULL REFERENCES unidad_analisis (id) ON DELETE CASCADE,
    evento_id  integer NOT NULL REFERENCES evento_historico (id) ON DELETE CASCADE,
    PRIMARY KEY (unidad_id, evento_id)
);

CREATE TABLE etiqueta (
    unidad_id        integer PRIMARY KEY REFERENCES unidad_analisis (id) ON DELETE CASCADE,
    clase_observada  clase_susceptibilidad NOT NULL,
    clase_manual     clase_susceptibilidad,
    indice_manual    numeric(6, 2),
    regla            varchar(120) NOT NULL DEFAULT '0 eventos = Baja, 1 = Media, 2 o más = Alta'
);

CREATE TABLE modelo (
    id                serial PRIMARY KEY,
    algoritmo         varchar(40) NOT NULL,
    version           varchar(40) NOT NULL,
    hiperparametros   jsonb NOT NULL DEFAULT '{}',
    ruta_archivo      varchar(200),
    f1_por_clase      jsonb,
    f1_macro          numeric(6, 4),
    auc               numeric(6, 4),
    matriz_confusion  jsonb,
    activo            boolean NOT NULL DEFAULT false,
    fecha             timestamp NOT NULL DEFAULT now(),
    usuario_id        integer REFERENCES usuario (id)
);
-- Solo un modelo activo a la vez
CREATE UNIQUE INDEX modelo_un_activo ON modelo (activo) WHERE activo;

CREATE TABLE prediccion (
    id              serial PRIMARY KEY,
    unidad_id       integer NOT NULL REFERENCES unidad_analisis (id) ON DELETE CASCADE,
    modelo_id       integer NOT NULL REFERENCES modelo (id) ON DELETE CASCADE,
    clase_predicha  clase_susceptibilidad NOT NULL,
    prob_baja       numeric(6, 4) NOT NULL,
    prob_media      numeric(6, 4) NOT NULL,
    prob_alta       numeric(6, 4) NOT NULL,
    shap            jsonb,                       -- aporte de cada variable a la clase Alta
    fecha           timestamp NOT NULL DEFAULT now(),
    UNIQUE (unidad_id, modelo_id)
);

CREATE TABLE cluster (
    unidad_id    integer NOT NULL REFERENCES unidad_analisis (id) ON DELETE CASCADE,
    ejecucion    varchar(40) NOT NULL,           -- p. ej. 'kmeans-k2-2026-12-09'
    grupo        integer NOT NULL,
    es_anomalia  boolean NOT NULL DEFAULT false,
    vigilancia   boolean NOT NULL DEFAULT false,
    PRIMARY KEY (unidad_id, ejecucion)
);

CREATE TABLE carga (
    id          serial PRIMARY KEY,
    usuario_id  integer REFERENCES usuario (id),
    tipo        varchar(20) NOT NULL,
    archivo     varchar(200) NOT NULL,
    estado      estado_carga NOT NULL DEFAULT 'pendiente',
    informe     jsonb,
    fecha       timestamp NOT NULL DEFAULT now()
);

-- Vista para el mapa: cada unidad con la predicción del modelo activo, en EPSG:4326.
CREATE VIEW v_mapa AS
SELECT u.id, u.codigo, u.apodo, c.nombre AS cuenca,
       p.clase_predicha, p.prob_baja, p.prob_media, p.prob_alta,
       e.clase_manual, e.indice_manual, m.version AS modelo_version,
       ST_AsGeoJSON(ST_Transform(u.geom, 4326), 6)::jsonb AS geojson
FROM unidad_analisis u
JOIN cuenca c ON c.id = u.cuenca_id
LEFT JOIN modelo m ON m.activo
LEFT JOIN prediccion p ON p.unidad_id = u.id AND p.modelo_id = m.id
LEFT JOIN etiqueta e ON e.unidad_id = u.id;
