"""Reentrenamiento con los reportes ciudadanos aprobados, guardando una versión nueva del modelo.

Parte de dataset_v2 (el del modelo final) y le suma, a cada unidad, los eventos que vienen de
reportes ciudadanos aprobados (tabla evento_historico con fuente 'Reporte ciudadano'). La etiqueta se
recalcula con la misma regla del dataset (0 eventos = Baja, 1 = Media, 2 o más = Alta).

Entrena el mismo algoritmo y balanceo del modelo final (Random Forest con pesos de clase), lo valida
con GroupKFold por microcuenca igual que siempre, y guarda:
- models/modelo_v2.<n>.joblib y .json  (n = 1, 2, 3...; nunca se sobrescribe una versión)
- una fila nueva en la tabla `modelo` (inactiva), con métricas y cuántos reportes incluyó.

El modelo activo no cambia: el analista compara las métricas y decide.

Uso: python -m src.modelo.reentrenar
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.modelo.entrenar import (CLASES, COLUMNA_ETIQUETA, _ajustar, codificar_etiquetas, validar,
                                 variables_de)

RAIZ = Path(__file__).resolve().parents[2]
DATASET = RAIZ / "data" / "processed" / "dataset_v2.csv"
CARPETA = RAIZ / "models"
FINAL = CARPETA / "modelo_final.json"
FUENTE_REPORTES = "Reporte ciudadano"


def eventos_por_reportes(cur) -> dict[str, int]:
    """Código de unidad -> eventos aprobados que vienen de reportes ciudadanos."""
    cur.execute("""SELECT u.codigo, count(*) FROM unidad_evento ue
                   JOIN evento_historico e ON e.id = ue.evento_id
                   JOIN unidad_analisis u ON u.id = ue.unidad_id
                   WHERE e.fuente = %s GROUP BY u.codigo""", (FUENTE_REPORTES,))
    return dict(cur.fetchall())


def dataset_con_reportes(extra: dict[str, int], ruta=DATASET) -> pd.DataFrame:
    df = pd.read_csv(ruta)
    df["n_eventos"] = df["n_eventos"] + df["id_unidad"].map(extra).fillna(0).astype(int)
    df[COLUMNA_ETIQUETA] = pd.cut(df["n_eventos"], [-1, 0, 1, np.inf], labels=CLASES).astype(str)
    return df


def siguiente_version(carpeta=CARPETA) -> str:
    usados = [int(p.stem.split(".")[-1]) for p in carpeta.glob("modelo_v2.*.joblib") if p.stem.split(".")[-1].isdigit()]
    return f"v2.{max(usados, default=0) + 1}"


def reentrenar(cur, usuario_id: int | None = None, carpeta=CARPETA) -> dict:
    final = json.loads(FINAL.read_text(encoding="utf-8"))
    algoritmo, balanceo = final["algoritmo"], final["balanceo"]

    extra = eventos_por_reportes(cur)
    n_reportes = int(sum(extra.values()))
    df = dataset_con_reportes(extra)

    metricas = validar(df, algoritmo, balanceo=balanceo)
    numericas, categoricas = variables_de(df)
    modelo = _ajustar(algoritmo, df[numericas + categoricas], codificar_etiquetas(df[COLUMNA_ETIQUETA]), balanceo)

    version = siguiente_version(carpeta)
    ruta = carpeta / f"modelo_{version}.joblib"
    meta = {
        "version": version, "algoritmo": algoritmo, "balanceo": balanceo,
        "fecha": dt.datetime.now().isoformat(timespec="seconds"),
        "dataset": DATASET.name + f" + {n_reportes} eventos de reportes ciudadanos",
        "reportes_incluidos": n_reportes,
        "unidades_con_reportes": sorted(extra),
        "etiquetas": df[COLUMNA_ETIQUETA].value_counts().reindex(CLASES, fill_value=0).to_dict(),
        "variables": numericas + categoricas, "clases": CLASES, "metricas": metricas,
        "modelo_base": {"version": final["version"], "f1_macro": final["metricas"]["f1_macro"],
                        "auc": final["metricas"]["auc"]},
    }
    joblib.dump(modelo, ruta)
    (carpeta / f"modelo_{version}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=float),
                                                     encoding="utf-8")

    from psycopg.types.json import Jsonb
    m = metricas
    cur.execute("""INSERT INTO modelo (algoritmo, version, hiperparametros, ruta_archivo, f1_por_clase, f1_macro, auc,
                                       matriz_confusion, activo, usuario_id, reportes_incluidos)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,false,%s,%s) RETURNING id""",
                (algoritmo, version, Jsonb({"balanceo": balanceo, "validacion": "GroupKFold por microcuenca"}),
                 str(ruta.relative_to(RAIZ)).replace("\\", "/"),
                 Jsonb(m["f1_por_clase"]), m["f1_macro"], m["auc"],
                 Jsonb(m["matriz_confusion"]["valores"]), usuario_id, n_reportes))
    meta["id_modelo"] = cur.fetchone()[0]
    meta["ruta"] = str(ruta.relative_to(RAIZ)).replace("\\", "/")
    return meta


if __name__ == "__main__":
    import psycopg

    from app.backend.base_datos import url_base

    with psycopg.connect(url_base()) as con, con.cursor() as cur:
        resultado = reentrenar(cur)
        con.commit()
    print(json.dumps({k: resultado[k] for k in ("version", "reportes_incluidos", "etiquetas", "id_modelo")},
                     indent=2, ensure_ascii=False))
    print("F1 macro:", round(resultado["metricas"]["f1_macro"], 3), "| AUC:", resultado["metricas"]["auc"])
