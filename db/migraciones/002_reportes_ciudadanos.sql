-- Reportes ciudadanos de derrumbes o crecientes. Entran como 'pendiente_revision'; el analista los
-- revisa en su panel, y solo los aprobados se vuelven eventos y cuentan para reentrenar el modelo.
-- Se puede correr varias veces sin dañar nada.
DO $$ BEGIN
    CREATE TYPE estado_reporte AS ENUM ('pendiente_revision', 'aprobado', 'rechazado');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE IF NOT EXISTS reporte_ciudadano (
    id                 serial PRIMARY KEY,
    tipo               tipo_evento NOT NULL,
    fecha_evento       date NOT NULL,
    descripcion        text,
    contacto           varchar(120),                -- opcional; no se muestra en público
    lat                numeric(9, 6) NOT NULL,
    lon                numeric(9, 6) NOT NULL,
    geom               geometry(Point, 9377) NOT NULL,
    unidad_id          integer REFERENCES unidad_analisis (id),   -- unidad donde cae (PostGIS)
    estado             estado_reporte NOT NULL DEFAULT 'pendiente_revision',
    cruce              jsonb,                       -- variables de la unidad y lluvia de esa fecha
    fecha_reporte      timestamp NOT NULL DEFAULT now(),
    revisado_por       integer REFERENCES usuario (id),
    fecha_revision     timestamp,
    nota_revision      text,
    evento_id          integer REFERENCES evento_historico (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS reporte_geom_gist ON reporte_ciudadano USING gist (geom);
CREATE INDEX IF NOT EXISTS reporte_estado ON reporte_ciudadano (estado);

-- Versión del modelo: de qué datos salió (cuántos reportes aprobados incluía).
ALTER TABLE modelo ADD COLUMN IF NOT EXISTS reportes_incluidos integer NOT NULL DEFAULT 0;
