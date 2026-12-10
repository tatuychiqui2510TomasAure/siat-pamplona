# Backend de SIAT-Pamplona (Área 3A)

API REST con FastAPI. Esta versión es un **esqueleto**: tiene todas las rutas de la Tabla 5 del informe (sección 2.4) y responde con datos de ejemplo, para que el frontend se conecte desde ya y, cuando estén listos la base de datos y el modelo, solo se cambie la lógica interna sin tocar las rutas.

## Cómo correrlo

Desde la raíz del repositorio:

```bash
pip install -r requirements.txt
uvicorn app.backend.main:app --reload
```

- Documentación interactiva (probar rutas desde el navegador): http://localhost:8000/docs
- Contrato en formato OpenAPI (para generar un cliente en el frontend): http://localhost:8000/openapi.json
- Pruebas: `pytest`

Variables de entorno opcionales (van en `.env`, que no se sube a Git): `SIAT_SECRET_KEY`, `SIAT_MINUTOS_TOKEN`, `SIAT_CORS_ORIGENES` (por defecto `http://localhost:5173,http://localhost:3000`), `SIAT_MODO_DEMO`.

## Modo demo y modo real

- **Demo** (`SIAT_MODO_DEMO=1`, por defecto): datos de ejemplo de `datos_demo.py` (las 9 microcuencas del boceto).
- **Real** (`SIAT_MODO_DEMO=0`): `datos_reales.py` sirve las 160 unidades del Área 2 con sus geometrías reales, la predicción y el SHAP del modelo final (`models/modelo_final.joblib`), el método manual reconstruido por unidad, los eventos de SIT-NORTE, el agrupamiento k-means y la lluvia real de la estación ISER Pamplona. La simulación usa el modelo final.

```powershell
$env:SIAT_MODO_DEMO = "0"
uvicorn app.backend.main:app --reload
```

Si `SIAT_DB_URL` está definida (en el entorno o en `.env`), unidades, eventos, modelos y usuarios salen de la base PostgreSQL + PostGIS (`db/README.md`); si no, de `models/api/datos_reales.json`.

Para actualizar los datos reales después de reentrenar: `python -m src.modelo.exportar_api` (regenera `models/api/datos_reales.json`) y luego `python -m db.cargar_datos` (recarga la base).
Aún simulado en modo real: el entrenamiento desde la API (`POST /api/modelos/entrenar`) y la carga y validación de archivos.

## Usuarios de prueba

| Correo | Clave | Rol |
|---|---|---|
| `admin@siat.local` | `admin123` | admin |
| `analista@siat.local` | `analista123` | analista |
| `consulta@siat.local` | `consulta123` | consulta |

## Rutas

Todas llevan el prefijo `/api`. Las consultas son públicas; cargar datos, entrenar y activar modelos exigen la cabecera `Authorization: Bearer <token>` de un analista.

| Método | Ruta | Quién | Vista del frontend |
|---|---|---|---|
| POST | `/api/auth/login` | público | Inicio de sesión |
| GET | `/api/unidades?clase=&cuenca=` | público | Mapa (GeoJSON + indicadores en `meta`) |
| GET | `/api/unidades/{id}` | público | Ficha (atributos, predicción, SHAP, método manual, eventos) |
| GET | `/api/reportes/{pdf\|csv\|geojson}` | público | Exportar (el PDF responde 501: pendiente) |
| POST | `/api/datos/carga` | analista | Datos (`multipart/form-data`: `tipo` y `archivo`) |
| GET | `/api/datos/carga/{id}` | analista | Datos (estado e informe de validación) |
| GET | `/api/modelos` | público | Modelos (métricas y matriz de confusión) |
| POST | `/api/modelos/entrenar` | analista | Modelos |
| PUT | `/api/modelos/{id}/activar` | analista | Modelos |
| POST | `/api/prediccion/simular` | público | Simulador y formulario de unidad nueva |
| GET | `/api/clusters` | público | Grupos y anomalías |
| GET | `/api/eventos` | público | Capa de eventos del mapa **(extra)** |
| GET | `/api/modelos/{id}/importancia` | público | Importancia aprendida vs. peso manual **(extra)** |
| GET | `/api/estaciones/{codigo}/precipitacion` | público | Serie de tiempo de lluvia **(extra)** |

Las tres rutas marcadas **(extra)** no están en la Tabla 5: las piden los requisitos RF-08, RF-09/RF-11 y la observación del profesor sobre series de tiempo.

## Convenciones para el frontend

- **Errores:** siempre `{"detail": "mensaje en español"}`; en el 422 de validación `detail` es una lista de campos. Códigos usados: 401 sin token o token vencido, 403 rol sin permiso, 404 no existe, 413 archivo muy grande, 422 datos inválidos, 501 sin implementar.
- **GeoJSON:** coordenadas `[longitud, latitud]` en EPSG:4326, listas para Leaflet. En la base de datos las capas quedan en EPSG:9377; la conversión se hace al servirlas.
- **Probabilidades:** objeto con llaves `Baja`, `Media`, `Alta`, así que `probabilidades[clase_predicha]` funciona directo.
- **Tareas largas:** la carga de datos devuelve `id_tarea` y se consulta cada segundo hasta que `estado` sea `completada` o `con_errores`. En demo, la primera consulta responde `validando` y la segunda el resultado.
- **Descargas:** `/api/reportes/...` exige token, así que se pide con `fetch` y el resultado se guarda como archivo; un `<a href>` no envía la cabecera.
- **Modo demo:** cada respuesta trae `X-Datos-Demo: true`; sirve para mostrar la etiqueta «Prototipo: valores ilustrativos» como en el boceto.

## Qué es real y qué es de ejemplo

- **Real:** los atributos morfométricos de las 9 microcuencas y su índice del método manual (Excel de `data/raw/`), y los tres eventos de La Piñuela.
- **De ejemplo:** clases y probabilidades predichas, SHAP, métricas de los modelos, grupos, lluvia, usuarios y las geometrías (dibujo esquemático del boceto ubicado cerca de Pamplona, no los límites reales). La precipitación máxima diaria y la cobertura boscosa de cada unidad también son valores del boceto.
- El simulador usa el modelo logístico de juguete del boceto, distinto de las probabilidades de la ficha. Con el modelo real ambos saldrán del mismo modelo.

## Organización del código

```
app/backend/
  main.py          crea la app, CORS y registra las rutas
  config.py        configuración (variables de entorno)
  seguridad.py     JWT, bcrypt y control por roles
  esquemas.py      contrato de datos (Pydantic): lo que entra y sale de cada ruta
  rutas/           un archivo por grupo de rutas; solo reciben y devuelven
  servicios.py     la lógica; aquí se cambia de «demo» a «real»
  datos_demo.py    datos de ejemplo
```

## Para pasar de demo a real

Los puntos están marcados con `TODO(real)` en `servicios.py`:

1. **Base de datos (3A.2):** unidades, predicciones, modelos, cargas y usuarios salen de PostgreSQL/PostGIS (Tabla 7 del informe).
2. **Modelo (Área 2):** `motor_simulacion` y las predicciones pasan a `src/modelo/predecir.py`. Hay que traducir los nombres de la API a las columnas de `CONTRATOS.md` (por ejemplo `pendiente_media` → `pendiente_media_pct`, `tc_kirpich_min` → `tc_min`).
3. **Entrenamiento y validación de cargas:** correr en segundo plano y responder `en_cola`/`entrenando`.
4. **SHAP:** leerlo de la predicción guardada o calcularlo con `TreeExplainer`.
5. **Reporte PDF:** WeasyPrint.
6. **Pendiente del informe fuera de esta versión:** gestión de usuarios (CU-02), eliminación de datos y modelos solo para el administrador (RNF-03), capa de red de drenaje del mapa.

## Decisiones tomadas que conviene confirmar

- Las rutas «Analista» solo las usa el rol `analista`; el administrador no entra (el informe le asigna usuarios y respaldos). Se cambia en `seguridad.py` (`SOLO_ANALISTA`).
- Los ids de unidad van de 0 a 8, como en el boceto y el informe (La Piñuela es la Nº 2). `CONTRATOS.md` habla de «1 a 9» para `id_microcuenca`.
- `cobertura_boscosa_pct` se agregó como atributo numérico para el simulador; no está en la Tabla 7.
