"""Crea las tablas y carga los datos reales de SIAT-Pamplona en PostgreSQL + PostGIS.

Lee la conexión de la variable de entorno SIAT_DB_URL, por ejemplo
    postgresql://siat:CLAVE@localhost:5432/siat
(ponla en el archivo .env, que no se sube a Git).

Uso, desde la raíz del repositorio:
    python -m db.cargar_datos            # crea el esquema (borra lo anterior) y carga todo

Fuentes: models/api/datos_reales.json (python -m src.modelo.exportar_api),
data/interim/unidades_v0.geojson, data/processed/dataset_v2.csv,
data/processed/grupos_unidades.csv, data/raw/precipitacion/ y los eventos de
src/datos/eventos.py.
"""
import json
import os
from datetime import datetime
from pathlib import Path

import geopandas as gpd
import pandas as pd
import psycopg
from psycopg.types.json import Jsonb

RAIZ = Path(__file__).resolve().parents[1]
CRS = 9377
TIPO = {"remocion_masa": "remocion", "inundación": "creciente", "avenida_torrencial": "avenida"}


def _leer_env():
    """Lee .env de la raíz si existe (sin dependencias extra)."""
    archivo = RAIZ / ".env"
    if archivo.exists():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            if "=" in linea and not linea.lstrip().startswith("#"):
                k, v = linea.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def _estaciones():
    """Estaciones IDEAM con coordenadas del catálogo nacional."""
    cat = pd.read_excel(RAIZ / "data/raw/precipitacion/cne_ideam_catalogo_estaciones.xls")
    for k in ("LATITUD", "LONGITUD"):
        cat[k] = pd.to_numeric(cat[k].astype(str).str.replace(",", "."), errors="coerce")
    cat["CODIGO"] = cat["CODIGO"].astype(str)
    lluvia = pd.read_csv(RAIZ / "data/raw/precipitacion/dhime_estaciones_1972_2026.csv")
    lluvia["fecha"] = pd.to_datetime(lluvia["Fecha"]).dt.date
    lluvia["codigo"] = lluvia["CodigoEstacion"].astype(str)
    est = cat[cat["CODIGO"].isin(lluvia["codigo"].unique())]
    est = gpd.GeoDataFrame(est, geometry=gpd.points_from_xy(est["LONGITUD"], est["LATITUD"]), crs=4326).to_crs(CRS)
    return est, lluvia.groupby(["codigo", "fecha"], as_index=False)["Valor"].sum()


def cargar(url=None):
    _leer_env()
    url = url or os.environ["SIAT_DB_URL"]
    datos = json.loads((RAIZ / "models/api/datos_reales.json").read_text(encoding="utf-8"))
    por_codigo = {u["codigo"]: u for u in datos["unidades"]}
    unidades = gpd.read_file(RAIZ / "data/interim/unidades_v0.geojson").to_crs(CRS)
    dataset = pd.read_csv(RAIZ / "data/processed/dataset_v2.csv").set_index("id_unidad")
    grupos = pd.read_csv(RAIZ / "data/processed/grupos_unidades.csv").set_index("id_unidad")

    from app.backend.datos_demo import USUARIOS
    from src.datos.eventos import cargar_eventos
    eventos = cargar_eventos().to_crs(CRS)
    estaciones, lluvia = _estaciones()

    with psycopg.connect(url, autocommit=False) as con, con.cursor() as cur:
        cur.execute((RAIZ / "db/esquema.sql").read_text(encoding="utf-8"))
        # Cambios posteriores al esquema (centroides, reportes ciudadanos...). Son idempotentes.
        for migracion in sorted((RAIZ / "db/migraciones").glob("*.sql")):
            cur.execute(migracion.read_text(encoding="utf-8"))

        for u in USUARIOS.values():
            cur.execute("INSERT INTO usuario (nombre, correo, hash_clave, rol) VALUES (%s,%s,%s,%s)",
                        (u["nombre"], u["correo"], u["hash_clave"], u["rol"]))

        cuenca = unidades.union_all()
        cur.execute("INSERT INTO cuenca (nombre, area_km2, geom) VALUES (%s, %s, ST_Multi(ST_GeomFromText(%s, %s))) "
                    "RETURNING id", (datos["cuenca"], round(cuenca.area / 1e6, 4), cuenca.wkt, CRS))
        cuenca_id = cur.fetchone()[0]

        for _, g in unidades.iterrows():
            u, d = por_codigo[g["id_unidad"]], dataset.loc[g["id_unidad"]]
            cur.execute(
                """INSERT INTO unidad_analisis (id, cuenca_id, codigo, apodo, grupo_validacion, en_monteadentro, area_km2,
                   perimetro_km, melton, razon_relieve, pendiente_media, gravelius, factor_forma, densidad_drenaje,
                   coef_torrencialidad, long_cauce_km, tc_kirpich_min, geom)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, ST_Multi(ST_GeomFromText(%s, %s)))""",
                (u["id"], cuenca_id, u["codigo"], u["apodo"], int(d["id_microcuenca"]), u["en_monteadentro"],
                 u["area"], u["perimetro"], u["melton"], u["razon_relieve"], u["pendiente"], u["gravelius"], u["forma"],
                 u["densidad"], u["torrencialidad"], u["cauce"], u["tc"], g.geometry.wkt, CRS))
            cur.execute(
                """INSERT INTO atributo_ambiental VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (u["id"], d["lluvia_max_24h_mm"], d["cobertura"], d["litologia"], d["pct_bosque"], d["pct_pastos"],
                 d["pct_cultivos"], d["pct_construido"], d["dist_via_m"], d["dist_via_principal_m"],
                 d["densidad_vias_km_km2"], d["dist_urbano_m"], d["edificaciones_km2"], d["pendiente_p90_pct"],
                 d["pct_ladera_fuerte"], d["relieve_m"]))
            clase_manual = "Baja" if u["indice_manual"] <= 1.75 else ("Media" if u["indice_manual"] < 3.75 else "Alta")
            cur.execute("INSERT INTO etiqueta (unidad_id, clase_observada, clase_manual, indice_manual) VALUES (%s,%s,%s,%s)",
                        (u["id"], d["etiqueta"], clase_manual, u["indice_manual"]))

        for _, e in estaciones.iterrows():
            cur.execute("INSERT INTO estacion (codigo_ideam, nombre, geom) VALUES (%s,%s, ST_GeomFromText(%s, %s)) RETURNING id",
                        (e["CODIGO"], e["NOMBRE"], e.geometry.wkt, CRS))
            est_id = cur.fetchone()[0]
            filas = lluvia[lluvia["codigo"] == e["CODIGO"]]
            with cur.copy("COPY precipitacion (estacion_id, fecha, valor_mm) FROM STDIN") as copia:
                for f in filas.itertuples():
                    copia.write_row((est_id, f.fecha, f.Valor))

        for _, e in eventos.iterrows():
            fecha = e["fecha_ocurrencia"].date() if pd.notna(e["fecha_ocurrencia"]) else None
            cur.execute("INSERT INTO evento_historico (tipo, fecha, fuente, descripcion, geom) "
                        "VALUES (%s,%s,%s,%s, ST_GeomFromText(%s, %s))",
                        (TIPO[e["tipo_evento"]], fecha, e.get("fuente") or "SIT-NORTE",
                         e.get("nombre_evento") or e.get("descripcion_evento"), e.geometry.wkt, CRS))
        # Centroides en WGS84 (una vez), para el modo Monitoreo (Open-Meteo)
        cur.execute("UPDATE unidad_analisis SET centroide_lat = ST_Y(c), centroide_lon = ST_X(c) "
                    "FROM (SELECT id AS uid, ST_Transform(ST_Centroid(geom), 4326) AS c FROM unidad_analisis) t "
                    "WHERE id = t.uid")
        # Relación unidad-evento por ubicación (PostGIS)
        cur.execute("INSERT INTO unidad_evento SELECT u.id, e.id FROM unidad_analisis u "
                    "JOIN evento_historico e ON ST_Within(e.geom, u.geom)")

        ids_modelo = {}
        for m in datos["modelos"]:
            cur.execute(
                """INSERT INTO modelo (algoritmo, version, hiperparametros, ruta_archivo, f1_por_clase, f1_macro, auc,
                   matriz_confusion, activo, fecha) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                (m["algoritmo"], m["version"], Jsonb(m["hiperparametros"]),
                 "models/modelo_final.joblib" if m["activo"] else None,
                 Jsonb(dict(zip(["Baja", "Media", "Alta"], m["f1"]))), m["f1_macro"], m["auc"], Jsonb(m["matriz"]),
                 m["activo"], datetime.fromisoformat(m["fecha"])))
            ids_modelo[m["id"]] = cur.fetchone()[0]
        activo = ids_modelo[next(m["id"] for m in datos["modelos"] if m["activo"])]
        for u in datos["unidades"]:
            cur.execute("INSERT INTO prediccion (unidad_id, modelo_id, clase_predicha, prob_baja, prob_media, prob_alta, shap) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s)", (u["id"], activo, u["clase"], *u["prob"], Jsonb(u["shap"])))

        ejecucion = f"kmeans-k{datos['clusters']['k']}"
        for codigo, g in grupos.iterrows():
            cur.execute("INSERT INTO cluster VALUES (%s,%s,%s,%s,%s)",
                        (por_codigo[codigo]["id"], ejecucion, int(g["grupo"]), bool(g["anomalia"]), bool(g["vigilancia"])))
        con.commit()

        resumen = {}
        for tabla in ("usuario", "cuenca", "unidad_analisis", "atributo_ambiental", "estacion", "precipitacion",
                      "evento_historico", "unidad_evento", "etiqueta", "modelo", "prediccion", "cluster"):
            cur.execute(f"SELECT count(*) FROM {tabla}")
            resumen[tabla] = cur.fetchone()[0]
    print(resumen)
    return resumen


if __name__ == "__main__":
    cargar()
