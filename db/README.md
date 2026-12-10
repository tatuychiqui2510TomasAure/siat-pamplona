# Base de datos (PostgreSQL + PostGIS)

`esquema.sql` crea las tablas de la Tabla 7 del informe (sección 2.6): usuario, cuenca, unidad_analisis, atributo_ambiental, estacion, precipitacion, evento_historico, unidad_evento, etiqueta, modelo, prediccion, cluster y carga, más la vista `v_mapa` (cada unidad con la predicción del modelo activo, en GeoJSON EPSG:4326). Geometrías en EPSG:9377.

`cargar_datos.py` crea el esquema (borra lo que haya) y lo llena con los datos reales: 160 unidades con sus atributos y geometrías, 9 estaciones IDEAM con ~55.000 días de lluvia, 110 eventos con su relación espacial a las unidades, etiquetas, método manual, los 3 modelos, las 160 predicciones del modelo activo con su SHAP y el agrupamiento.

## Cómo levantarla

Necesita PostGIS. En Windows, la forma más simple es Docker Desktop:

```powershell
copy .env.example .env      # y cambia las claves dentro de .env
docker compose up -d db
conda activate siat-pamplona
pip install "psycopg[binary]"
python -m db.cargar_datos
```

Sin Docker: instala PostGIS para tu PostgreSQL con Stack Builder (viene con el instalador de PostgreSQL), crea una base `siat` y pon su dirección en `SIAT_DB_URL` dentro de `.env`.

## Estado

- Probada en PostgreSQL 17 con PostGIS 3.6: todas las tablas cargan, 96 de 110 eventos quedan unidos a su unidad y `v_mapa` devuelve las 160 unidades en coordenadas geográficas.
- Algunas instalaciones de PostGIS no traen EPSG:9377; `esquema.sql` lo agrega si el usuario tiene permiso. Si no, un superusuario debe correr el `INSERT INTO spatial_ref_sys` que está al inicio de `esquema.sql`.
- La API en modo real lee de la base cuando `SIAT_DB_URL` está definida (`app/backend/base_datos.py`): unidades, eventos, modelos y usuarios. Si no está o la base no responde, usa `models/api/datos_reales.json`.
