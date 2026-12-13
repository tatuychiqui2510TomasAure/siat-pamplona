"""Lectura de la base de datos PostgreSQL + PostGIS para el modo real.

datos_reales.py la usa cuando SIAT_DB_URL está definida (en el entorno o en el archivo
.env de la raíz). Devuelve un diccionario con la misma forma que
models/api/datos_reales.json, así que el resto del backend no cambia.

Salen de la base: unidades (atributos, geometría, predicción del modelo activo, SHAP,
método manual, eventos y grupo k-means), eventos, modelos con sus métricas y usuarios.
Siguen saliendo del archivo exportado: los atributos que recibe el modelo en la
simulación (`atributos_modelo`), la importancia global, las etiquetas de variables y el
resumen del agrupamiento, que la base no guarda.
"""
import json
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def url_base() -> str | None:
    """SIAT_DB_URL del entorno o, si no está, del archivo .env de la raíz."""
    if os.getenv("SIAT_DB_URL"):
        return os.environ["SIAT_DB_URL"]
    archivo = RAIZ / ".env"
    if archivo.exists():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith("SIAT_DB_URL="):
                return linea.split("=", 1)[1].strip() or None
    return None


def _num(v):
    return None if v is None else float(v)


def _poligono(geojson: dict) -> dict:
    """La base guarda MultiPolygon; el frontend dibuja Polygon. Se toma la parte mayor."""
    if geojson["type"] == "MultiPolygon":
        partes = sorted(geojson["coordinates"], key=lambda p: len(p[0]), reverse=True)
        return {"type": "Polygon", "coordinates": partes[0]}
    return geojson


def leer(url: str, respaldo: dict) -> dict:
    """Arma los datos del modo real desde la base. `respaldo` es el JSON exportado."""
    import psycopg

    por_id = {u["id"]: u for u in respaldo["unidades"]}
    nombres_modelo = {m["algoritmo"]: m["nombre"] for m in respaldo["modelos"]}

    with psycopg.connect(url, connect_timeout=5) as con, con.cursor() as cur:
        cur.execute("SELECT nombre FROM cuenca LIMIT 1")
        cuenca = cur.fetchone()[0]

        cur.execute(
            """SELECT u.id, u.codigo, u.apodo, u.en_monteadentro, u.area_km2, u.perimetro_km, u.pendiente_media,
                      u.razon_relieve, u.melton, u.densidad_drenaje, u.coef_torrencialidad, u.long_cauce_km,
                      u.gravelius, u.factor_forma, u.tc_kirpich_min,
                      e.indice_manual, e.clase_observada::text,
                      p.clase_predicha::text, p.prob_baja, p.prob_media, p.prob_alta, p.shap,
                      a.precip_max_diaria_mm, a.pct_bosque,
                      c.grupo, c.es_anomalia, c.vigilancia,
                      (SELECT count(*) FROM unidad_evento ue WHERE ue.unidad_id = u.id),
                      ST_AsGeoJSON(ST_Transform(u.geom, 4326), 6)
               FROM unidad_analisis u
               JOIN etiqueta e ON e.unidad_id = u.id
               JOIN prediccion p ON p.unidad_id = u.id
               JOIN modelo m ON m.id = p.modelo_id AND m.activo
               LEFT JOIN atributo_ambiental a ON a.unidad_id = u.id
               LEFT JOIN cluster c ON c.unidad_id = u.id
               ORDER BY u.id""")
        unidades = []
        for f in cur.fetchall():
            (id_, codigo, apodo, monte, area, perim, pend, rr, melton, dens, torr, cauce, grav, forma, tc,
             indice, etiqueta, clase, pb, pm, pa, shap, precip, bosque, grupo, anom, vig, n_ev, geo) = f
            unidades.append(dict(
                id=id_, codigo=codigo, apodo=apodo, en_monteadentro=monte,
                area=_num(area), perimetro=_num(perim), pendiente=_num(pend), razon_relieve=_num(rr),
                melton=_num(melton), densidad=_num(dens), torrencialidad=_num(torr), cauce=_num(cauce),
                gravelius=_num(grav), forma=_num(forma), tc=_num(tc), indice_manual=_num(indice),
                clase=clase, prob=[_num(pb), _num(pm), _num(pa)], etiqueta_real=etiqueta, n_eventos=n_ev,
                grupo=grupo, anomalia=bool(anom), vigilancia=bool(vig),
                precip_max_diaria_mm=_num(precip), cobertura_boscosa_pct=None if bosque is None else round(float(bosque), 1),
                # Las columnas exactas que recibe el modelo no están en la base
                atributos_modelo=por_id[id_]["atributos_modelo"],
                shap=shap or {}, geometria=_poligono(json.loads(geo)),
            ))

        cur.execute(
            """SELECT e.id, ue.unidad_id, e.tipo::text, e.fecha, e.fuente, e.descripcion,
                      ST_X(ST_Transform(e.geom, 4326)), ST_Y(ST_Transform(e.geom, 4326))
               FROM evento_historico e JOIN unidad_evento ue ON ue.evento_id = e.id
               ORDER BY e.id""")
        eventos = [dict(id=i, unidad_id=u, tipo=t, fecha=f.isoformat() if f else None, fuente=fu,
                        descripcion=d, coordenadas=[round(x, 6), round(y, 6)])
                   for i, u, t, f, fu, d, x, y in cur.fetchall()]

        cur.execute("""SELECT id, algoritmo, version, fecha, f1_por_clase, f1_macro, auc, matriz_confusion,
                              hiperparametros, activo, ruta_archivo FROM modelo ORDER BY id""")
        modelos = [dict(id=i, algoritmo=a, nombre=nombres_modelo.get(a, a), version=v,
                        fecha=fe.isoformat(timespec="seconds"),
                        f1=[f1[c] for c in ("Baja", "Media", "Alta")], f1_macro=_num(fm), auc=_num(auc),
                        matriz=mat, hiperparametros=h, activo=act, ruta=ruta)
                   for i, a, v, fe, f1, fm, auc, mat, h, act, ruta in cur.fetchall()]

        cur.execute("SELECT correo, nombre, rol::text, hash_clave FROM usuario WHERE activo")
        usuarios = {c: dict(correo=c, nombre=n, rol=r, hash_clave=h) for c, n, r, h in cur.fetchall()}

    return {**respaldo, "cuenca": cuenca, "unidades": unidades, "eventos": eventos, "modelos": modelos,
            "usuarios": usuarios}
