"""Clasificadores propios. Van en un módulo aparte para que joblib pueda cargar
el modelo desde la API (si la clase quedara en el script que se ejecuta con
`python -m`, el archivo .joblib no se podría abrir desde otro programa)."""

import numpy as np
from xgboost import XGBClassifier


class XGBConClases(XGBClassifier):
    """XGBoost exige clases 0..k-1 consecutivas. Si en una partición falta una
    clase (por ejemplo, no hay unidades Media), se recodifican al entrenar y se
    devuelven los códigos originales en classes_ y predict."""

    def fit(self, X, y, **kwargs):
        self.clases_originales_ = np.unique(y)
        y = np.searchsorted(self.clases_originales_, y)
        super().fit(X, y, **kwargs)
        return self

    @property
    def classes_(self):
        return self.clases_originales_

    @classes_.setter
    def classes_(self, valor):
        pass  # XGBoost intenta fijarlo al entrenar; se conserva el original

    def predict(self, X, **kwargs):
        return self.clases_originales_[np.asarray(super().predict(X, **kwargs)).astype(int)]
