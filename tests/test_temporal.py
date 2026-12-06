"""Pruebas de las ventanas de los modelos temporales (sin TensorFlow)."""

import numpy as np

from src.modelo.temporal import ventanas


def test_ventanas_un_paso_y_multistep():
    X = np.arange(20, dtype=float).reshape(10, 2)
    y = np.array([0, 0, 0, 1, 0, 0, 0, 0, 1, 0], dtype=float)
    Xw, yw, fin = ventanas(X, y, ventana=3, horizonte=0)
    assert Xw.shape == (8, 3, 2) and yw[0] == y[2] and fin[0] == 2
    Xm, ym, fm = ventanas(X, y, ventana=3, horizonte=2)
    assert ym.shape[1] == 2
    assert list(ym[0]) == [1, 0]  # días 3 y 4, después de la ventana 0..2
    assert Xm[-1][-1].tolist() == X[7].tolist()
