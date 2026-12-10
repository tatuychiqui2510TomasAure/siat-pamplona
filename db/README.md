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

- Probada la carga completa en un PostgreSQL 17 local, pero **sin PostGIS** (geometrías como texto): todas las tablas se llenan bien. Falta probar con PostGIS la relación espacial unidad-evento y la vista `v_mapa`.
- La API todavía no lee de la base: en modo real usa `models/api/datos_reales.json`. Pasar `app/backend/datos_reales.py` a consultas SQL es el siguiente paso (tarea 3A.2).
