"""Área 2 → Área 3A: exporta todo lo que la API necesita en modo real.

Genera `models/api/datos_reales.json` con las unidades (geometría, atributos,
predicción del modelo final, SHAP, método manual reconstruido, grupo y
anomalía), los eventos, las métricas de los modelos, la importancia de
variables y el agrupamiento. El backend lo lee en `app/backend/datos_reales.py`
cuando `SIAT_MODO_DEMO=0`, sin tener que cargar geopandas ni SHAP al arrancar.

Uso:
    python -m src.modelo.exportar_api
"""

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from src.datos.eventos import cargar_eventos
from src.modelo.agrupamiento import agrupar
from src.modelo.entrenar import validar
from src.modelo.explicar import importancia_global, valores_shap
from src.modelo.metodo_manual import PESOS, aplicar
from src.modelo.predecir import cargar_modelo, predecir
from src.modelo.variables import CLASES

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "models" / "api" / "datos_reales.json"
APODOS = {"U0541": "La Piñuela"}
CUENCA = "Alta Pamplonita"

ETIQUETAS = {
    "area_km2": "Área", "perimetro_km": "Perímetro", "pendiente_media_pct": "Pendiente media",
    "pendiente_p90_pct": "Pendiente (10 % más empinado)", "pct_ladera_fuerte": "Laderas > 60 %",
    "melton": "Índice de Melton", "relieve_m": "Relieve", "kc": "Gravelius (Kc)",
    "factor_forma": "Factor de forma (Rf)", "densidad_drenaje": "Densidad de drenaje",
    "tc_min": "Tiempo de concentración", "lluvia_max_24h_mm": "Precip. máx. diaria",
    "dist_via_m": "Dist. a vía", "dist_via_principal_m": "Dist. a vía principal",
    "densidad_vias_km_km2": "Densidad de vías", "dist_urbano_m": "Dist. a casco urbano",
    "edificaciones_km2": "Edificaciones por km²", "pct_bosque": "Cobertura boscosa",
    "pct_pastos": "Pastos", "pct_cultivos": "Cultivos", "pct_construido": "Área construida",
    "cobertura": "Cobertura dominante", "litologia": "Litología",
}
# Variable del modelo -> nombre en la API (esquemas.AtributosMorfometricos)
A_API = {"melton": "melton", "pendiente_media_pct": "pendiente_media", "relieve_m": "razon_relieve",
         "densidad_drenaje": "densidad_drenaje", "kc": "gravelius", "factor_forma": "factor_forma",
         "tc_min": "tc_kirpich_min"}
PESO_MANUAL_API = {"melton": PESOS["melton"], "pendiente_media_pct": PESOS["pendiente"],
                   "relieve_m": PESOS["razon_relieve"], "densidad_drenaje": PESOS["densidad_drenaje"],
                   "kc": PESOS["gravelius"], "factor_forma": PESOS["factor_forma"], "tc_min": PESOS["tc"]}
TIPO_API = {"remocion_masa": "remocion", "inundación": "creciente", "avenida_torrencial": "avenida"}
NOMBRES = {"regresion_logistica": "Regresión logística", "random_forest": "Random Forest", "xgboost": "XGBoost"}


def _num(u):
    return int(u[1:])


def _poligono(geom):
    if geom.geom_type == "MultiPolygon":
        geom = max(geom.geoms, key=lambda g: g.area)
    return {"type": "Polygon", "coordinates": [[[round(x, 6), round(y, 6)] for x, y in geom.exterior.coords]]}


def exportar(salida=SALIDA):
    dataset = pd.read_csv(RAIZ / "data" / "processed" / "dataset_v2.csv")
    unidades = gpd.read_file(RAIZ / "data" / "interim" / "unidades_v0.geojson").to_crs(4326)
    unidades = unidades.drop(columns=["n_eventos"]).merge(
        dataset[["id_unidad", "lluvia_max_24h_mm", "pct_bosque", "etiqueta", "n_eventos"]], on="id_unidad")
    manual = aplicar(unidades)
    modelo = cargar_modelo(RAIZ / "models" / "modelo_final.joblib")
    meta = json.loads((RAIZ / "models" / "modelo_final.json").read_text(encoding="utf-8"))
    X = dataset.set_index("id_unidad").loc[unidades["id_unidad"], modelo.variables_siat].reset_index(drop=True)
    pred = pd.DataFrame(predecir(modelo, X))
    sv, variables = valores_shap(modelo, X)
    alta = list(modelo.classes_).index(CLASES.index("Alta"))
    grupos, info = agrupar(dataset)
    grupos = grupos.set_index("id_unidad")

    lista = []
    for i, u in unidades.iterrows():
        p = pred.iloc[i]["probabilidades"]
        shap_u = {v: round(float(sv[i, j, alta]), 4) for j, v in enumerate(variables)}
        g = grupos.loc[u["id_unidad"]]
        lista.append({
            "id": _num(u["id_unidad"]), "codigo": u["id_unidad"], "apodo": APODOS.get(u["id_unidad"]),
            "en_monteadentro": bool(u["en_monteadentro"]),
            "area": round(u["area_km2"], 4), "perimetro": round(u["perimetro_km"], 4),
            "pendiente": round(u["pendiente_media_pct"], 2), "razon_relieve": round(u["razon_relieve"], 4),
            "melton": round(u["melton"], 4), "densidad": round(u["densidad_drenaje"], 4),
            "torrencialidad": round(u["coef_torrencialidad"], 4), "cauce": round(u["long_cauce_km"], 4),
            "gravelius": round(u["kc"], 4), "forma": round(u["factor_forma"], 4), "tc": round(u["tc_min"], 4),
            "indice_manual": float(manual.loc[i, "indice_manual"]),
            "clase": pred.iloc[i]["clase"], "prob": [p[c] for c in CLASES],
            "etiqueta_real": u["etiqueta"], "n_eventos": int(u["n_eventos"]),
            "grupo": int(g["grupo"]), "anomalia": bool(g["anomalia"]), "vigilancia": bool(g["vigilancia"]),
            "precip_max_diaria_mm": round(u["lluvia_max_24h_mm"], 1), "cobertura_boscosa_pct": round(u["pct_bosque"], 1),
            "atributos_modelo": {k: (v if isinstance(v, str) else round(float(v), 4)) for k, v in X.iloc[i].items()},
            "shap": shap_u, "geometria": _poligono(u.geometry),
        })

    # Eventos dentro del área de estudio, asignados a su unidad
    ev = cargar_eventos().to_crs(4326)
    cruce = gpd.sjoin(ev, unidades[["id_unidad", "geometry"]], predicate="within")
    eventos = []
    for k, (_, e) in enumerate(cruce.iterrows(), 1):
        fecha = e["fecha_ocurrencia"]
        eventos.append({
            "id": k, "unidad_id": _num(e["id_unidad"]), "tipo": TIPO_API[e["tipo_evento"]],
            "fecha": fecha.strftime("%Y-%m-%d") if pd.notna(fecha) else "",
            "fuente": e.get("fuente") or "SIT-NORTE",
            "descripcion": str(e.get("nombre_evento") or e.get("descripcion_evento") or e["tipo_evento"])[:300],
            "coordenadas": [round(e.geometry.x, 6), round(e.geometry.y, 6)],
        })

    # Modelos: los tres algoritmos de v2 con pesos de clase, misma validación espacial
    modelos = []
    for k, alg in enumerate(["regresion_logistica", "random_forest", "xgboost"], 1):
        m = validar(dataset, alg, balanceo="pesos")
        modelos.append({
            "id": k, "algoritmo": alg, "nombre": NOMBRES[alg], "version": "v2-final" if alg == meta["algoritmo"] else "v2",
            "fecha": meta["fecha"], "f1": [round(m["f1_por_clase"][c], 3) for c in CLASES],
            "f1_macro": round(m["f1_macro"], 3), "auc": round(m["auc"], 3), "matriz": m["matriz_confusion"]["valores"],
            "hiperparametros": {"balanceo": "pesos_clase", "validacion": "GroupKFold", "semilla": 42},
            "activo": alg == meta["algoritmo"],
        })

    imp = importancia_global(modelo, X).set_index("variable")["importancia"]
    comparables = imp.reindex(list(PESO_MANUAL_API))
    importancia = [{"variable": A_API[v], "etiqueta": ETIQUETAS[v], "peso_manual": round(w / sum(PESO_MANUAL_API.values()), 3),
                    "shap_medio_normalizado": round(float(comparables[v] / comparables.sum()), 3)}
                   for v, w in PESO_MANUAL_API.items()]

    perfil = info["perfil"]
    probs = pd.Series({u["codigo"]: u["prob"][2] for u in lista})
    clusters = {
        "algoritmo": "kmeans", "k": info["k"],
        "silueta": round(float(info["siluetas"].set_index("k").loc[info["k"], "silueta"]), 3),
        "grupos": [{"grupo": int(g), "n_unidades": int(perfil.loc[g, "unidades"]),
                    "prob_alta_media": round(float(probs[grupos.index[grupos["grupo"] == g]].mean()), 3),
                    "area_media_km2": float(perfil.loc[g, "area_km2"]),
                    "pendiente_media": float(perfil.loc[g, "pendiente_media_pct"])} for g in perfil.index],
    }

    datos = {"cuenca": CUENCA, "etiquetas_variables": ETIQUETAS, "unidades": lista, "eventos": eventos,
             "modelos": modelos, "importancia": importancia, "clusters": clusters,
             "metodo_manual": "Reconstruido con src/modelo/metodo_manual.py (reglas y pesos del estudio previo)."}
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    print(f"{salida.relative_to(RAIZ)}: {len(lista)} unidades, {len(eventos)} eventos, {len(modelos)} modelos")
    return datos


if __name__ == "__main__":
    exportar()
