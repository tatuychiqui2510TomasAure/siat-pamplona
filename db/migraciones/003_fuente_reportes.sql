-- Origen de cada reporte: 'ciudadano' (formulario) o 'ambee' (API de desastres de Ambee).
-- id_externo evita importar dos veces el mismo evento de una API.
ALTER TABLE reporte_ciudadano ADD COLUMN IF NOT EXISTS fuente varchar(20) NOT NULL DEFAULT 'ciudadano';
ALTER TABLE reporte_ciudadano ADD COLUMN IF NOT EXISTS id_externo varchar(120);
CREATE UNIQUE INDEX IF NOT EXISTS reporte_id_externo ON reporte_ciudadano (fuente, id_externo) WHERE id_externo IS NOT NULL;
