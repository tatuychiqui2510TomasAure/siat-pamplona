"""Modo Monitoreo: lluvia real y pronóstico de Open-Meteo para el centroide de cada unidad.

Open-Meteo (https://open-meteo.com) es gratuito para uso no comercial y no pide llave.
Para cada centroide se pide la lluvia diaria de los últimos 30 días y el pronóstico de 7 días;
con eso se calcula el nivel de alerta por lluvia de hoy y de cada día del pronóstico
(src/modelo/alerta_lluvia.py) y se combina con la clase de susceptibilidad de la unidad.

Los centroides se leen de la base (columnas centroide_lat/lon de unidad_analisis); si no hay base,
se calculan de las geometrías que ya sirve la API. La respuesta se guarda en memoria una hora
para no repetir consultas.
"""
from __future__ import annotations

import datetime as dt
import json
import time
import urllib.parse
import urllib.request

from src.modelo import alerta_lluvia

URL = "https://api.open-meteo.com/v1/forecast"
DIAS_PASADOS = 30
DIAS_PRONOSTICO = 7
CACHE_SEGUNDOS = 3600
POR_CONSULTA = 50  # coordenadas por petición

_cache: dict = {"t": 0.0, "datos": None}


def _centroides_geojson(coleccion: dict) -> dict[int, tuple[float, float]]:
    """Centroide (lat, lon) de cada polígono, por si la base no está disponible."""
    salida = {}
    for f in coleccion["features"]:
        anillo = f["geometry"]["coordinates"][0]
        # Centroide de área del anillo exterior (fórmula del polígono).
        a = cx = cy = 0.0
        for (x0, y0), (x1, y1) in zip(anillo, anillo[1:]):
            c = x0 * y1 - x1 * y0
            a += c
            cx += (x0 + x1) * c
            cy += (y0 + y1) * c
        if abs(a) < 1e-12:
            lon = sum(p[0] for p in anillo) / len(anillo)
            lat = sum(p[1] for p in anillo) / len(anillo)
        else:
            lon, lat = cx / (3 * a), cy / (3 * a)
        salida[f["id"]] = (round(lat, 5), round(lon, 5))
    return salida


def centroides(coleccion: dict) -> tuple[dict[int, tuple[float, float]], str]:
    from app.backend import base_datos, config

    url = None if config.MODO_DEMO else base_datos.url_base()  # en demo las unidades no son las de la base
    if url:
        try:
            import psycopg
            with psycopg.connect(url, connect_timeout=5) as con, con.cursor() as cur:
                cur.execute("SELECT id, centroide_lat, centroide_lon FROM unidad_analisis "
                            "WHERE centroide_lat IS NOT NULL")
                filas = cur.fetchall()
            ids = {f["id"] for f in coleccion["features"]}
            if filas and ids <= {i for i, _, _ in filas}:
                return {i: (float(la), float(lo)) for i, la, lo in filas}, "base de datos (PostGIS)"
        except Exception:  # noqa: BLE001 - sin base o sin la columna: se calculan
            pass
    return _centroides_geojson(coleccion), "calculados de las geometrías"


def _consultar_open_meteo(puntos: list[tuple[float, float]]) -> list[dict]:
    resultados = []
    for i in range(0, len(puntos), POR_CONSULTA):
        lote = puntos[i:i + POR_CONSULTA]
        params = {
            "latitude": ",".join(str(p[0]) for p in lote),
            "longitude": ",".join(str(p[1]) for p in lote),
            "daily": "precipitation_sum",
            "past_days": DIAS_PASADOS,
            "forecast_days": DIAS_PRONOSTICO + 1,  # incluye hoy
            "timezone": "America/Bogota",
        }
        pedido = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params),
                                        headers={"User-Agent": "siat-pamplona/0.1"})
        with urllib.request.urlopen(pedido, timeout=20) as r:
            datos = json.loads(r.read().decode("utf-8"))
        resultados.extend(datos if isinstance(datos, list) else [datos])
    return resultados


def _celda(punto: tuple[float, float], paso: float = 0.02) -> tuple[float, float]:
    return (round(round(punto[0] / paso) * paso, 4), round(round(punto[1] / paso) * paso, 4))


def monitoreo(coleccion: dict, forzar: bool = False) -> dict:
    if not forzar and _cache["datos"] and time.time() - _cache["t"] < CACHE_SEGUNDOS:
        return _cache["datos"]

    cents, origen = centroides(coleccion)
    clases = {f["id"]: f["properties"]["clase_predicha"] for f in coleccion["features"]}
    codigos = {f["id"]: f["properties"]["codigo"] for f in coleccion["features"]}
    ids = [i for i in clases if i in cents]

    # Los modelos meteorológicos tienen celdas de 2 a 11 km y las unidades miden menos de 1 km²: se agrupan
    # los centroides en una malla de 0,02° (~2 km) y se consulta cada punto de la malla una sola vez.
    celda = {i: _celda(cents[i]) for i in ids}
    unicos = sorted(set(celda.values()))
    respuesta = dict(zip(unicos, _consultar_open_meteo(unicos)))

    hoy = dt.date.today()
    # Cada punto meteorológico se evalúa una vez (hoy + 7 días) y se reparte a sus unidades.
    por_punto = {}
    for punto, r in respuesta.items():
        fechas = [dt.date.fromisoformat(f) for f in r["daily"]["time"]]
        lluvia = [v or 0.0 for v in r["daily"]["precipitation_sum"]]
        k_hoy = fechas.index(hoy) if hoy in fechas else min(DIAS_PASADOS, len(fechas) - 1)
        evs = alerta_lluvia.evaluar_lote([(lluvia[max(0, k - 29):k + 1], fechas[k])
                                          for k in range(k_hoy, len(fechas))])
        por_punto[punto] = (evs, lluvia[k_hoy:])

    unidades, conteo = [], {n: 0 for n in alerta_lluvia.NIVELES}
    for i in ids:
        evs, lluvia = por_punto[celda[i]]
        dias = [{"fecha": ev["fecha"], "lluvia_mm": round(mm, 1), "nivel_lluvia": ev["nivel"],
                 "alerta": alerta_lluvia.alerta_final(clases[i], ev["nivel"])} for ev, mm in zip(evs, lluvia)]
        hoy_ev = evs[0]
        peor = max(dias, key=lambda d: alerta_lluvia.NIVELES.index(d["alerta"]))
        alerta_hoy = dias[0]["alerta"]
        conteo[alerta_hoy] += 1
        unidades.append({
            "id_unidad": i, "codigo": codigos[i], "lat": cents[i][0], "lon": cents[i][1],
            "clase_susceptibilidad": clases[i],
            "lluvia_24h_mm": hoy_ev["lluvia_24h_mm"], "lluvia_72h_mm": hoy_ev["lluvia_72h_mm"],
            "lluvia_30d_mm": hoy_ev["lluvia_30d_mm"], "nivel_lluvia": hoy_ev["nivel"],
            "alerta": alerta_hoy, "peor_alerta_7d": peor["alerta"], "fecha_peor": peor["fecha"],
            "pronostico": dias,
        })

    datos = {
        "fuente": "Open-Meteo (open-meteo.com), modelos meteorológicos por coordenada",
        "centroides": origen,
        "puntos_consultados": len(unicos),
        "actualizado": dt.datetime.now().isoformat(timespec="minutes"),
        "fecha": hoy.isoformat(),
        "conteo_alerta_hoy": conteo,
        "unidades": unidades,
    }
    _cache.update(t=time.time(), datos=datos)
    return datos
