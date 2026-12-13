-- Agrega los centroides (WGS84) a una base ya cargada. En una base nueva no hace falta:
-- db/esquema.sql ya trae las columnas y db/cargar_datos.py las llena.
-- psql "$SIAT_DB_URL" -f db/migraciones/001_centroides.sql
ALTER TABLE unidad_analisis ADD COLUMN IF NOT EXISTS centroide_lat numeric(9, 6);
ALTER TABLE unidad_analisis ADD COLUMN IF NOT EXISTS centroide_lon numeric(9, 6);
UPDATE unidad_analisis
SET centroide_lat = ST_Y(c), centroide_lon = ST_X(c)
FROM (SELECT id AS uid, ST_Transform(ST_Centroid(geom), 4326) AS c FROM unidad_analisis) t
WHERE id = t.uid;
