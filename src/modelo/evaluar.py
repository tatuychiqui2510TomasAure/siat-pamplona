"""Área 2: métricas de evaluación (F1 por clase, F1 macro, AUC y matriz de confusión)."""

import numpy as np
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, recall_score, roc_auc_score

from src.modelo.variables import CLASES


def metricas(y_real, y_pred, probabilidades) -> dict:
    """Calcula las métricas sobre códigos de clase 0..2 (ver CLASES).

    El AUC se calcula uno contra el resto y solo con las clases presentes en
    y_real; si hay una sola clase no se puede calcular y queda en None.
    """
    y_real, y_pred = np.asarray(y_real), np.asarray(y_pred)
    codigos = list(range(len(CLASES)))
    f1_clase = f1_score(y_real, y_pred, labels=codigos, average=None, zero_division=0)
    recall = recall_score(y_real, y_pred, labels=codigos, average=None, zero_division=0)

    presentes = sorted(set(y_real))
    auc = None
    if len(presentes) > 1:
        p = np.asarray(probabilidades)[:, presentes]
        p = p / p.sum(axis=1, keepdims=True)
        if len(presentes) == 2:
            auc = float(roc_auc_score(y_real == presentes[1], p[:, 1]))
        else:
            auc = float(roc_auc_score(y_real, p, multi_class="ovr", labels=presentes))

    # Versión binaria (evento sí/no): P(Media) + P(Alta) frente a Baja
    evento = y_real > 0
    auc_evento = pr_auc_evento = None
    if 0 < evento.sum() < len(evento):
        p_evento = np.asarray(probabilidades)[:, 1:].sum(axis=1)
        auc_evento = float(roc_auc_score(evento, p_evento))
        pr_auc_evento = float(average_precision_score(evento, p_evento))

    return {
        "auc_evento": auc_evento,
        "pr_auc_evento": pr_auc_evento,
        "f1_macro": float(f1_score(y_real, y_pred, labels=presentes, average="macro", zero_division=0)),
        "f1_por_clase": {c: float(v) for c, v in zip(CLASES, f1_clase)},
        "recall_alta": float(recall[CLASES.index("Alta")]),
        "auc": auc,
        "matriz_confusion": {
            "clases": CLASES,
            "valores": confusion_matrix(y_real, y_pred, labels=codigos).tolist(),
        },
    }
