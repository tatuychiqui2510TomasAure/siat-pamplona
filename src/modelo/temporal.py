"""Área 2: modelos temporales (cuándo), con la metodología de los cuadernos T17 y T18.

A diferencia de los modelos v1-v3 (dónde: clasifican unidades de terreno),
estos usan la serie diaria de Pamplona (`data/processed/serie_diaria.csv`):
ventanas de varios días de clima (variables exógenas) para estimar la
probabilidad de que ocurra un evento.

- Modelo 4 (un paso, T17): ventana de `VENTANA` días que termina hoy ->
  ¿hay evento hoy? RNN simple y LSTM multivariadas.
- Modelo 5 (multi-step, T18): la misma ventana -> probabilidad de evento en
  cada uno de los próximos `HORIZONTE` días. Salida directa de `HORIZONTE`
  valores (no recursiva: en el cuaderno T18 la recursión reinyecta la
  variable objetivo, que aquí es un evento 0/1 y no se puede reinyectar).
- Línea base: regresión logística con lluvia acumulada de 1, 3, 7, 15 y 30
  días, humedad del suelo y estacionalidad.

División temporal (nunca se mezclan fechas): entrenamiento 1981-2010 (42 días con evento),
validación 2011-2016 (21, parada temprana), prueba 2017-2026 (26). Los eventos son
el 0,5 % de los días, así que se usan pesos de clase y se evalúa con PR-AUC.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.preprocessing import MinMaxScaler, StandardScaler

RAIZ = Path(__file__).resolve().parents[2]
SERIE = RAIZ / "data" / "processed" / "serie_diaria.csv"
VENTANA = 30
HORIZONTE = 7
SEMILLA = 42
CORTES = {"train": ("1981-01-01", "2010-12-31"), "val": ("2011-01-01", "2016-12-31"),
          "test": ("2017-01-01", "2026-12-31")}
VARIABLES = ["lluvia_iser_mm", "lluvia_nasa_mm", "humedad_rel_pct", "temp_c",
             "humedad_suelo_sup", "humedad_suelo_raiz", "estacion_sin", "estacion_cos"]


def cargar_serie(ruta=SERIE):
    df = pd.read_csv(ruta, parse_dates=["fecha"], index_col="fecha")
    dia = df.index.dayofyear.to_numpy()
    df["estacion_sin"] = np.sin(2 * np.pi * dia / 365.25)
    df["estacion_cos"] = np.cos(2 * np.pi * dia / 365.25)
    return df


# ------------------------------------------------------------ ventanas

def ventanas(X, y, ventana=VENTANA, horizonte=0):
    """horizonte=0 -> objetivo = evento el último día de la ventana (modelo 4).
    horizonte=H -> objetivo = eventos de los H días siguientes (modelo 5).
    Devuelve también el índice del último día de cada ventana."""
    Xs, ys, fin = [], [], []
    ultimo = len(X) - horizonte
    for i in range(ventana, ultimo + 1):
        Xs.append(X[i - ventana:i])
        ys.append(y[i - 1] if horizonte == 0 else y[i:i + horizonte])
        fin.append(i - 1)
    return np.array(Xs, dtype="float32"), np.array(ys, dtype="float32"), np.array(fin)


def preparar(df, horizonte=0, ventana=VENTANA):
    """Escala con lo visto en entrenamiento y corta ventanas por periodo, según
    la fecha del último día de cada ventana."""
    X = df[VARIABLES].to_numpy(dtype="float64")
    y = df["evento"].to_numpy(dtype="float64")
    es_train = (df.index <= CORTES["train"][1])
    escala = MinMaxScaler().fit(X[es_train])
    Xw, yw, fin = ventanas(escala.transform(X), y, ventana, horizonte)
    fechas = df.index[fin]
    partes = {}
    for nombre, (a, b) in CORTES.items():
        m = (fechas >= a) & (fechas <= b)
        partes[nombre] = (Xw[m], yw[m], fechas[m])
    return partes


# ------------------------------------------------------------ redes

def _keras():
    import tensorflow as tf
    tf.keras.utils.set_random_seed(SEMILLA)
    return tf


def red(tipo, n_variables, salidas=1, ventana=VENTANA):
    """RNN simple o LSTM, como en los cuadernos del curso, con salida sigmoide
    (probabilidad de evento) y dropout por los pocos positivos."""
    tf = _keras()
    capa = tf.keras.layers.LSTM if tipo == "lstm" else tf.keras.layers.SimpleRNN
    modelo = tf.keras.Sequential([
        tf.keras.Input(shape=(ventana, n_variables)),
        capa(32, activation="tanh"),
        tf.keras.layers.Dropout(0.3),
        tf.keras.layers.Dense(16, activation="relu"),
        tf.keras.layers.Dense(salidas, activation="sigmoid"),
    ])
    modelo.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="binary_crossentropy",
                   metrics=[tf.keras.metrics.AUC(curve="PR", name="pr_auc")])
    return modelo


def entrenar_red(tipo, partes, salidas=1, epocas=60):
    tf = _keras()
    Xtr, ytr, _ = partes["train"]
    Xva, yva, _ = partes["val"]
    positivos = max(ytr.sum(), 1)
    peso = (ytr.size - positivos) / positivos
    # peso por muestra: más peso a las ventanas que contienen algún evento
    w = np.where(ytr.reshape(len(ytr), -1).max(axis=1) > 0, peso / salidas, 1.0)
    modelo = red(tipo, Xtr.shape[2], salidas)
    parar = tf.keras.callbacks.EarlyStopping(monitor="val_pr_auc", mode="max", patience=10,
                                             restore_best_weights=True)
    modelo.fit(Xtr, ytr, sample_weight=w, validation_data=(Xva, yva), epochs=epocas, batch_size=64,
               callbacks=[parar], verbose=0)
    return modelo


# ------------------------------------------------------------ línea base

def rasgos_base(df):
    """Lluvia antecedente y humedad del suelo, para la regresión logística."""
    r = pd.DataFrame(index=df.index)
    for d in (1, 3, 7, 15, 30):
        r[f"lluvia_{d}d"] = df["lluvia_iser_mm"].rolling(d, min_periods=1).sum()
    r["humedad_suelo_sup"] = df["humedad_suelo_sup"]
    r["humedad_suelo_raiz"] = df["humedad_suelo_raiz"]
    r["estacion_sin"] = df["estacion_sin"]
    r["estacion_cos"] = df["estacion_cos"]
    return r


def linea_base(df, horizonte=0):
    """Regresión logística; con horizonte H el objetivo es 'algún evento en los
    próximos H días' y se reporta igual que el modelo 5 agregado."""
    R = rasgos_base(df)
    y = df["evento"].astype(int)
    if horizonte:
        y = y[::-1].rolling(horizonte, min_periods=1).max()[::-1].shift(-1).fillna(0).astype(int)
    res = {}
    tr = R.index <= CORTES["train"][1]
    esc = StandardScaler().fit(R[tr])
    m = LogisticRegression(class_weight="balanced", max_iter=2000).fit(esc.transform(R[tr]), y[tr])
    for nombre, (a, b) in CORTES.items():
        s = (R.index >= a) & (R.index <= b)
        res[nombre] = (m.predict_proba(esc.transform(R[s]))[:, 1], y[s].to_numpy())
    return m, res


# ------------------------------------------------------------ métricas

def metricas(y, p):
    y = np.asarray(y).ravel()
    p = np.asarray(p).ravel()
    if y.sum() == 0:
        return {"PR_AUC": np.nan, "ROC_AUC": np.nan, "positivos": 0, "azar_PR_AUC": 0.0}
    return {"PR_AUC": average_precision_score(y, p), "ROC_AUC": roc_auc_score(y, p),
            "positivos": int(y.sum()), "azar_PR_AUC": float(y.mean())}


def guardar_alerta(df=None, ruta=RAIZ / "models" / "alerta_lluvia.joblib"):
    """Entrena la regresión logística de lluvia antecedente con TODA la serie y la
    guarda como pipeline (escalado + modelo) para el módulo de alerta. Se usa con
    `rasgos_base(serie)` de los últimos 30 días."""
    import joblib
    from sklearn.pipeline import make_pipeline
    df = cargar_serie() if df is None else df
    R, y = rasgos_base(df), df["evento"].astype(int)
    modelo = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)).fit(R, y)
    modelo.variables_siat = list(R.columns)
    joblib.dump(modelo, ruta)
    return modelo
