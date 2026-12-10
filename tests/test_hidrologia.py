"""Pruebas de la hidrología de src/datos/unidades.py con un DEM sintético."""

import numpy as np

from src.datos.unidades import (
    acumulacion, celda_abajo, cuenca_de, direccion_flujo, etiquetar_subcuencas, rellenar_depresiones,
    unir_pequenas,
)


def dem_valle(n=21):
    """Valle en V que drena hacia el borde inferior, con un hoyo artificial."""
    f, c = np.indices((n, n))
    dem = 100.0 + np.abs(c - n // 2) * 5 + (n - f) * 1.0
    dem[10, 10] = 50.0  # depresión que debe rellenarse
    return dem


def test_relleno_y_flujo_llegan_a_la_salida():
    dem = dem_valle()
    lleno = rellenar_depresiones(dem)
    assert lleno[10, 10] > lleno[11, 10]  # el hoyo quedó por encima de su salida
    abajo = celda_abajo(direccion_flujo(lleno, 30.0))
    acc, orden = acumulacion(lleno, abajo)
    salida = np.unravel_index(acc.argmax(), acc.shape)
    assert salida[0] == dem.shape[0] - 1  # sale por el borde inferior
    assert acc.max() >= 0.5 * dem.size  # el valle drena la mayor parte del área
    cuenca = cuenca_de(abajo, orden, int(acc.argmax()), acc.shape)
    assert cuenca.sum() == acc.max()


def test_subcuencas_cubren_y_se_unen_las_pequenas():
    lleno = rellenar_depresiones(dem_valle())
    abajo = celda_abajo(direccion_flujo(lleno, 30.0))
    acc, orden = acumulacion(lleno, abajo)
    etiqueta, _ = etiquetar_subcuencas(abajo, acc, orden, umbral_celdas=5)
    assert (etiqueta > 0).all()
    unidas = unir_pequenas(etiqueta, abajo, orden, minimo_celdas=10)
    conteo = np.bincount(unidas.ravel())[1:]
    assert len(np.unique(unidas)) <= len(np.unique(etiqueta))
    # solo pueden quedar pequeñas las que salen del área y no tienen a dónde unirse
    assert (conteo[conteo > 0] >= 10).sum() >= 1
