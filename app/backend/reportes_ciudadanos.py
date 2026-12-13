"""Reportes ciudadanos de derrumbes y crecientes (PostgreSQL + PostGIS).

Flujo (recomendación del profesor: nada de CSV en el repositorio):
1. Cualquier persona reporta fecha, tipo y punto. Se guarda en `reporte_ciudadano` con estado
   `pendiente_revision`. PostGIS dice en qué unidad cae; si cae fuera del área de estudio se rechaza.
2. Al guardarlo se hace el cruce automático: variables de esa unidad y lluvia de esa fecha
   (estación ISER en la base o, si la fecha no está, Open-Meteo), con el nivel de alerta por lluvia.
3. El analista lo revisa en su panel y lo aprueba o rechaza. Al aprobarlo se vuelve un
   `evento_historico` (fuente "Reporte ciudadano") y la etiqueta de la unidad se recalcula con la
   misma regla del dataset (0 eventos = Baja, 1 = Media, 2 o más = Alta).
4. El reentrenamiento (src/modelo/reentrenar.py) usa esos eventos y guarda una versión nueva.

Concurrencia: cada reporte es una fila nueva dentro de una transacción; dos personas que reportan a la
vez no se pisan (el problema que tendría un CSV).
"""
from __future__ import annotations

import datetime as dt
import json
import urllib.parse
import urllib.request

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from app.backend import base_datos, config
from src.modelo import alerta_lluvia

CRS = 9377
CODIGO_ISER = config.CODIGO_ESTACION
REGLA = "0 eventos = Baja, 1 = Media, 2 o más = Alta"

CAMPOS = ("id, tipo::text, fecha_evento, descripcion, contacto, lat, lon, unidad_id, estado::text, cruce, "
          "fecha_reporte, fecha_revision, nota_revision, evento_id, fuente")


def _conectar():
    import psycopg

    url = base_datos.url_base()
    if not url:
        raise HTTPException(503, "Los reportes ciudadanos necesitan la base de datos (SIAT_DB_URL en .env)")
    try:
        return psycopg.connect(url, connect_timeout=5)
    except Exception as error:  # noqa: BLE001
        raise HTTPException(503, f"No se pudo conectar a la base de datos: {error}") from error


def _fila(r, publico: bool = False) -> dict:
    d = dict(zip(["id", "tipo", "fecha_evento", "descripcion", "contacto", "lat", "lon", "unidad_id", "estado",
                  "cruce", "fecha_reporte", "fecha_revision", "nota_revision", "evento_id", "fuente"], r))
    for k in ("lat", "lon"):
        d[k] = float(d[k])
    for k in ("fecha_evento", "fecha_reporte", "fecha_revision"):
        d[k] = d[k].isoformat() if d[k] else None
    if publico:
        d.pop("contacto")
    return d


# ------------------------------------------------------------------ cruce automático

def _lluvia_iser(cur, fecha: dt.date) -> list[float] | None:
    cur.execute("""SELECT p.fecha, p.valor_mm FROM precipitacion p JOIN estacion e ON e.id = p.estacion_id
                   WHERE e.codigo_ideam = %s AND p.fecha BETWEEN %s AND %s ORDER BY p.fecha""",
                (CODIGO_ISER, fecha - dt.timedelta(days=29), fecha))
    filas = dict(cur.fetchall())
    if fecha not in filas:
        return None
    return [float(filas.get(fecha - dt.timedelta(days=29 - i), 0)) for i in range(30)]


def _lluvia_open_meteo(lat: float, lon: float, fecha: dt.date) -> list[float] | None:
    """Lluvia diaria de los 30 días hasta `fecha`: archivo histórico (ERA5) o, si es reciente, pronóstico."""
    reciente = (dt.date.today() - fecha).days < 7
    params = {"latitude": lat, "longitude": lon, "daily": "precipitation_sum", "timezone": "America/Bogota"}
    if reciente:
        url = "https://api.open-meteo.com/v1/forecast"
        params.update(past_days=30, forecast_days=1)
    else:
        url = "https://archive-api.open-meteo.com/v1/archive"
        params.update(start_date=(fecha - dt.timedelta(days=29)).isoformat(), end_date=fecha.isoformat())
    try:
        pedido = urllib.request.Request(url + "?" + urllib.parse.urlencode(params),
                                        headers={"User-Agent": "siat-pamplona/0.1"})
        with urllib.request.urlopen(pedido, timeout=20) as r:
            daily = json.loads(r.read().decode("utf-8"))["daily"]
    except Exception:  # noqa: BLE001 - sin internet: el cruce queda sin lluvia
        return None
    serie = dict(zip(daily["time"], daily["precipitation_sum"]))
    if fecha.isoformat() not in serie:
        return None
    return [float(serie.get((fecha - dt.timedelta(days=29 - i)).isoformat()) or 0) for i in range(30)]


def cruzar(cur, unidad_id: int, fecha: dt.date, lat: float, lon: float) -> dict:
    """Variables de la unidad y lluvia de la fecha del evento."""
    from app.backend import servicios

    unidad = servicios.obtener_unidad(unidad_id)
    cruce = {"unidad": {"codigo": unidad.get("codigo"), "clase_predicha": unidad.get("clase"),
                        "atributos": unidad.get("atributos_modelo", {})}}
    lluvia, fuente = _lluvia_iser(cur, fecha), "IDEAM ISER Pamplona (estación)"
    if lluvia is None:
        lluvia, fuente = _lluvia_open_meteo(lat, lon, fecha), "Open-Meteo (modelo, en el punto)"
    if lluvia is None:
        cruce["lluvia"] = None
        cruce["nota"] = "No se encontró lluvia para esa fecha; el analista puede revisarla a mano."
    else:
        ev = alerta_lluvia.evaluar(lluvia, fecha)
        cruce["lluvia"] = {**ev, "fuente": fuente}
    return cruce


# ------------------------------------------------------------------ operaciones

def crear(tipo: str, fecha_evento: dt.date, lat: float, lon: float, descripcion: str | None,
          contacto: str | None, fuente: str = "ciudadano", id_externo: str | None = None) -> dict:
    if fecha_evento > dt.date.today():
        raise HTTPException(422, "La fecha del evento no puede ser futura")
    with _conectar() as con, con.cursor() as cur:
        cur.execute(f"""SELECT u.id FROM unidad_analisis u
                        WHERE ST_Within(ST_Transform(ST_SetSRID(ST_MakePoint(%s, %s), 4326), {CRS}), u.geom)""",
                    (lon, lat))
        fila = cur.fetchone()
        if fila is None:
            raise HTTPException(422, "El punto está fuera del área de estudio (cuenca alta del río Pamplonita)")
        unidad_id = fila[0]
        cruce = cruzar(cur, unidad_id, fecha_evento, lat, lon)
        cur.execute(f"""INSERT INTO reporte_ciudadano (tipo, fecha_evento, descripcion, contacto, lat, lon, geom,
                                                       unidad_id, cruce, fuente, id_externo)
                        VALUES (%s, %s, %s, %s, %s, %s, ST_Transform(ST_SetSRID(ST_MakePoint(%s, %s), 4326), {CRS}),
                                %s, %s, %s, %s)
                        ON CONFLICT DO NOTHING
                        RETURNING {CAMPOS}""",
                    (tipo, fecha_evento, descripcion, contacto, lat, lon, lon, lat, unidad_id, Jsonb(cruce),
                     fuente, id_externo))
        fila = cur.fetchone()
        if fila is None:
            raise HTTPException(409, "Ese evento ya estaba importado")
        creado = _fila(fila, publico=True)
        con.commit()
    return creado


def listar(estado: str | None = None) -> list[dict]:
    with _conectar() as con, con.cursor() as cur:
        if estado:
            cur.execute(f"SELECT {CAMPOS} FROM reporte_ciudadano WHERE estado = %s ORDER BY fecha_reporte DESC",
                        (estado,))
        else:
            cur.execute(f"SELECT {CAMPOS} FROM reporte_ciudadano ORDER BY fecha_reporte DESC")
        return [_fila(r) for r in cur.fetchall()]


def _id_usuario(cur, correo: str) -> int | None:
    cur.execute("SELECT id FROM usuario WHERE correo = %s", (correo,))
    fila = cur.fetchone()
    return fila[0] if fila else None


def _recalcular_etiqueta(cur, unidad_id: int) -> str:
    cur.execute("SELECT count(*) FROM unidad_evento WHERE unidad_id = %s", (unidad_id,))
    n = cur.fetchone()[0]
    clase = "Baja" if n == 0 else "Media" if n == 1 else "Alta"
    cur.execute("""INSERT INTO etiqueta (unidad_id, clase_observada, regla) VALUES (%s, %s, %s)
                   ON CONFLICT (unidad_id) DO UPDATE SET clase_observada = EXCLUDED.clase_observada""",
                (unidad_id, clase, REGLA))
    return clase


def revisar(id_reporte: int, aprobar: bool, correo_analista: str, nota: str | None) -> dict:
    with _conectar() as con, con.cursor() as cur:
        cur.execute("SELECT estado::text, tipo::text, fecha_evento, unidad_id, descripcion FROM reporte_ciudadano "
                    "WHERE id = %s FOR UPDATE", (id_reporte,))
        fila = cur.fetchone()
        if fila is None:
            raise HTTPException(404, f"El reporte {id_reporte} no existe")
        estado, tipo, fecha, unidad_id, descripcion = fila
        if estado != "pendiente_revision":
            raise HTTPException(409, f"El reporte ya fue revisado ({estado})")

        evento_id, etiqueta = None, None
        if aprobar:
            cur.execute("""INSERT INTO evento_historico (tipo, fecha, fuente, descripcion, geom)
                           SELECT tipo, fecha_evento, 'Reporte ciudadano', descripcion, geom
                           FROM reporte_ciudadano WHERE id = %s RETURNING id""", (id_reporte,))
            evento_id = cur.fetchone()[0]
            cur.execute("INSERT INTO unidad_evento VALUES (%s, %s) ON CONFLICT DO NOTHING", (unidad_id, evento_id))
            etiqueta = _recalcular_etiqueta(cur, unidad_id)

        cur.execute(f"""UPDATE reporte_ciudadano
                        SET estado = %s, revisado_por = %s, fecha_revision = now(), nota_revision = %s, evento_id = %s
                        WHERE id = %s RETURNING {CAMPOS}""",
                    ("aprobado" if aprobar else "rechazado", _id_usuario(cur, correo_analista), nota, evento_id,
                     id_reporte))
        resultado = _fila(cur.fetchone())
        con.commit()
    resultado["etiqueta_unidad"] = etiqueta
    return resultado


def conteo() -> dict:
    with _conectar() as con, con.cursor() as cur:
        cur.execute("SELECT estado::text, count(*) FROM reporte_ciudadano GROUP BY estado")
        c = dict(cur.fetchall())
    return {e: c.get(e, 0) for e in ("pendiente_revision", "aprobado", "rechazado")}


def importar_ambee(dias: int = 29) -> dict:
    """Trae los eventos de Ambee cercanos y deja como pendientes los que caen en el área de estudio."""
    from app.backend import ambee

    crudos = ambee.consultar(dias)
    resumen = {"recibidos": len(crudos), "nuevos": 0, "ya_importados": 0, "fuera_del_area": 0,
               "tipo_no_aplica": 0, "ids": []}
    for e in crudos:
        n = ambee.normalizar(e)
        if n is None:
            resumen["tipo_no_aplica"] += 1
            continue
        try:
            r = crear(n["tipo"], min(n["fecha_evento"], dt.date.today()), n["lat"], n["lon"], n["descripcion"], None,
                      fuente="ambee", id_externo=n["id_externo"])
            resumen["nuevos"] += 1
            resumen["ids"].append(r["id"])
        except HTTPException as error:
            if error.status_code == 409:
                resumen["ya_importados"] += 1
            elif error.status_code == 422:
                resumen["fuera_del_area"] += 1
            else:
                raise
    return resumen
