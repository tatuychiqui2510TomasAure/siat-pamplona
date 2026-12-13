"""Eventos de la API de desastres naturales de Ambee (plan gratis: 100 consultas al día).

Los eventos cercanos a Pamplona entran a la misma cola de revisión que los reportes ciudadanos,
con fuente 'ambee' y estado pendiente_revision: el analista decide si son reales y si caen donde
dicen. Ambee solo guarda eventos recientes (alrededor de un mes), así que sirve para el monitoreo,
no para reconstruir el histórico.

La llave va en el archivo .env (no se sube a Git): AMBEE_API_KEY=...
"""
from __future__ import annotations

import datetime as dt
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from fastapi import HTTPException

RAIZ = Path(__file__).resolve().parents[2]
URL = "https://api.ambeedata.com/disasters/history/by-lat-lng"
CENTRO = (7.37, -72.64)  # centro aproximado de la cuenca alta del río Pamplonita

# Códigos de evento de Ambee -> tipo de evento del SIAT. Los demás (sismo, incendio...) no aplican.
TIPOS = {"FL": "creciente", "LS": "remocion", "MS": "remocion"}


def llave() -> str | None:
    if os.getenv("AMBEE_API_KEY"):
        return os.environ["AMBEE_API_KEY"].strip()
    archivo = RAIZ / ".env"
    if archivo.exists():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith("AMBEE_API_KEY="):
                return linea.split("=", 1)[1].strip() or None
    return None


def consultar(dias: int = 29) -> list[dict]:
    clave = llave()
    if not clave:
        raise HTTPException(503, "Falta AMBEE_API_KEY en el archivo .env")
    hasta = dt.datetime.now()
    desde = hasta - dt.timedelta(days=dias)
    params = {"lat": CENTRO[0], "lng": CENTRO[1], "from": desde.strftime("%Y-%m-%d %H:%M:%S"),
              "to": hasta.strftime("%Y-%m-%d %H:%M:%S")}
    pedido = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params),
                                    headers={"x-api-key": clave, "Content-type": "application/json",
                                             "User-Agent": "siat-pamplona/0.1"})
    try:
        with urllib.request.urlopen(pedido, timeout=20) as r:
            datos = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 404:  # Ambee responde 404 cuando no hay eventos en la zona
            return []
        if error.code == 400 and "older than one month" in error.read().decode("utf-8", "ignore"):
            raise HTTPException(422, "Ambee gratis solo da el último mes (máximo 29 días)") from error
        raise HTTPException(502, f"Ambee respondió {error.code}") from error
    except OSError as error:
        raise HTTPException(503, f"No se pudo consultar Ambee: {error}") from error
    eventos = datos.get("result") or datos.get("data") or []
    return eventos if isinstance(eventos, list) else []


def normalizar(e: dict) -> dict | None:
    """Pasa un evento de Ambee a la forma de un reporte; None si no es de un tipo que nos sirva."""
    codigo = str(e.get("event_type") or e.get("eventType") or "").upper()
    tipo = TIPOS.get(codigo)
    try:
        lat = float(e.get("lat"))
        lon = float(e.get("lng") if e.get("lng") is not None else e.get("lon"))
    except (TypeError, ValueError):
        return None
    fecha_txt = str(e.get("date") or e.get("created_time") or e.get("createdTime") or "")[:10]
    try:
        fecha = dt.date.fromisoformat(fecha_txt)
    except ValueError:
        return None
    if tipo is None:
        return None
    return {"tipo": tipo, "fecha_evento": fecha, "lat": lat, "lon": lon,
            "descripcion": f"Ambee {codigo}: {e.get('event_name') or e.get('eventName') or ''}".strip(),
            "id_externo": str(e.get("event_id") or e.get("eventId") or f"{codigo}-{fecha}-{lat:.4f}-{lon:.4f}")}
