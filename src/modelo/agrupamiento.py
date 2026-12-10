"""Área 2: agrupamiento no supervisado de unidades (requisito RF-10).

Agrupa las unidades solo por su terreno (parámetros morfométricos), sin mirar
las etiquetas, con k-means y con agrupamiento jerárquico de Ward. Después se
cruzan los grupos con los eventos:

- el grupo "menos susceptible" es el de menor pendiente media y el "más
  susceptible" el de mayor pendiente media (perfil morfométrico);
- anomalía: unidad CON evento dentro del grupo menos susceptible (su terreno
  parece tranquilo, pero tuvo eventos), como pide la propuesta;
- vigilancia: unidad SIN eventos registrados dentro del grupo más
  susceptible a la que el modelo final le da 50 % o más de probabilidad de
  evento (Media + Alta): terreno empinado y perfil de riesgo, pero sin
  registro; puede ser falta de reporte.

Uso:
    python -m src.modelo.agrupamiento     # guarda data/processed/grupos_unidades.csv
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

RAIZ = Path(__file__).resolve().parents[2]
DATASET = RAIZ / "data" / "processed" / "dataset_v2.csv"
SALIDA = RAIZ / "data" / "processed" / "grupos_unidades.csv"
SEMILLA = 42

# Solo terreno: el agrupamiento describe cómo es cada unidad, no dónde vive la gente
VARIABLES_TERRENO = ["area_km2", "pendiente_media_pct", "pendiente_p90_pct", "pct_ladera_fuerte", "melton",
                     "relieve_m", "kc", "factor_forma", "densidad_drenaje", "tc_min"]


def elegir_k(X, ks=range(2, 9)):
    """Coeficiente de silueta para cada k; se elige el mayor."""
    filas = []
    for k in ks:
        etiquetas = KMeans(n_clusters=k, n_init=20, random_state=SEMILLA).fit_predict(X)
        filas.append({"k": k, "silueta": silhouette_score(X, etiquetas)})
    tabla = pd.DataFrame(filas)
    return int(tabla.loc[tabla["silueta"].idxmax(), "k"]), tabla


def agrupar(df=None, k=None):
    df = pd.read_csv(DATASET) if df is None else df
    X = StandardScaler().fit_transform(np.log1p(df[VARIABLES_TERRENO].clip(lower=0)))
    k_sil, siluetas = elegir_k(X)
    k = k or k_sil
    kmeans = KMeans(n_clusters=k, n_init=20, random_state=SEMILLA).fit(X)
    ward = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)

    r = df[["id_unidad", "etiqueta", "n_eventos"]].copy()
    r["grupo"] = kmeans.labels_ + 1
    r["grupo_ward"] = ward + 1
    r["con_evento"] = r["n_eventos"] > 0
    tasa = r.groupby("grupo")["con_evento"].mean()
    pendiente = df["pendiente_media_pct"].groupby(r["grupo"]).mean()
    tranquilo, activo = pendiente.idxmin(), pendiente.idxmax()
    r["tasa_eventos_grupo"] = r["grupo"].map(tasa).round(3)

    from src.modelo.predecir import cargar_modelo, predecir
    modelo = cargar_modelo(RAIZ / "models" / "modelo_final.joblib")
    pred = pd.DataFrame(predecir(modelo, df))
    r["prob_evento"] = pred["probabilidades"].map(lambda p: p["Media"] + p["Alta"]).round(3).to_numpy()
    r["anomalia"] = (r["grupo"] == tranquilo) & r["con_evento"]
    r["vigilancia"] = (r["grupo"] == activo) & ~r["con_evento"] & (r["prob_evento"] >= 0.5)

    perfil = df[VARIABLES_TERRENO].groupby(r["grupo"]).mean().round(2)
    perfil.insert(0, "unidades", r["grupo"].value_counts().sort_index())
    perfil["% con evento"] = (tasa * 100).round(1)
    info = {"k": k, "siluetas": siluetas, "perfil": perfil,
            "acuerdo_kmeans_ward": adjusted_rand_score(r["grupo"], r["grupo_ward"]),
            "grupo_tranquilo": int(tranquilo), "grupo_activo": int(activo)}
    return r, info


if __name__ == "__main__":
    r, info = agrupar()
    r.to_csv(SALIDA, index=False)
    pd.set_option("display.width", 200)
    print(info["siluetas"].round(3).to_string(index=False))
    print(f"k = {info['k']}, acuerdo k-means/Ward (ARI) = {info['acuerdo_kmeans_ward']:.2f}")
    print(info["perfil"].to_string())
    print(f"anomalías: {r['anomalia'].sum()}, vigilancia: {r['vigilancia'].sum()}")
