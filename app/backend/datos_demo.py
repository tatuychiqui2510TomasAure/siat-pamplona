"""Datos de ejemplo del prototipo (modo demo).

Qué es real y qué es ilustrativo:

- REAL: los atributos morfométricos y el índice del método manual de las 9 microcuencas
  (data/raw/PARAMETROS_MORFOMETRICOS_MONTEADENTRO_.xlsx, hoja «suceptibilidad»), y la
  existencia de los tres eventos de La Piñuela (informe, sección 1.1).
- ILUSTRATIVO: clases y probabilidades predichas, SHAP, métricas de los modelos,
  grupos de clustering, geometrías esquemáticas, series de lluvia y usuarios.
  Son los mismos valores del boceto de la interfaz (app/frontend/boceto-siat-pamplona.html)
  para que backend y frontend muestren lo mismo.

Cuando existan la base de datos (tarea 3A.2) y el modelo entrenado (Área 2), este módulo
se reemplaza por consultas reales dentro de servicios.py, sin cambiar las rutas.
"""
import bcrypt

CUENCA = "Monteadentro"

# ---------------------------------------------------------------- unidades de análisis
# En el prototipo cada unidad es una de las 9 microcuencas; la subdivisión en unidades de
# 0,2 a 1 km² (Área 1) las reemplazará. Los ids 0 a 8 coinciden con el informe
# (La Piñuela es la microcuenca Nº 2) y con el boceto de la interfaz.
UNIDADES = [
    dict(id=0, area=1.6340, perimetro=6.2370, pendiente=40.1, razon_relieve=0.2593, melton=0.8948,
         densidad=0.7722, torrencialidad=0.6120, cauce=2.7000, gravelius=1.3764, forma=0.2533,
         tc=14.3846, indice_manual=2.02, clase="Media", prob=(0.22, 0.58, 0.20), grupo=2, anomalia=False),
    dict(id=1, area=1.3518, perimetro=5.9500, pendiente=45.8, razon_relieve=0.5132, melton=0.8139,
         densidad=1.6726, torrencialidad=0.7398, cauce=1.3641, gravelius=1.4436, forma=0.2897,
         tc=6.5376, indice_manual=2.14, clase="Media", prob=(0.14, 0.51, 0.35), grupo=2, anomalia=False),
    dict(id=2, area=1.5098, perimetro=6.1234, pendiente=47.5, razon_relieve=0.5756, melton=0.9830,
         densidad=2.1657, torrencialidad=0.6623, cauce=1.3898, gravelius=1.4058, forma=0.1926,
         tc=6.3452, indice_manual=2.40, clase="Alta", prob=(0.04, 0.18, 0.78), grupo=3, anomalia=False,
         apodo="La Piñuela"),
    dict(id=3, area=0.3983, perimetro=3.6352, pendiente=39.2, razon_relieve=0.4785, melton=0.2524,
         densidad=2.0991, torrencialidad=2.5108, cauce=0.8360, gravelius=1.6249, forma=0.2357,
         tc=4.6069, indice_manual=2.14, clase="Baja", prob=(0.55, 0.35, 0.10), grupo=1, anomalia=False),
    dict(id=4, area=0.4464, perimetro=3.1924, pendiente=39.5, razon_relieve=0.4358, melton=0.2339,
         densidad=1.7990, torrencialidad=2.2399, cauce=0.8031, gravelius=1.3478, forma=0.4308,
         tc=4.6302, indice_manual=2.14, clase="Baja", prob=(0.61, 0.31, 0.08), grupo=1, anomalia=False),
    dict(id=5, area=0.4118, perimetro=2.9706, pendiente=43.7, razon_relieve=0.3652, melton=0.2246,
         densidad=3.2198, torrencialidad=2.4284, cauce=0.9583, gravelius=1.3058, forma=0.2648,
         tc=5.6781, indice_manual=2.14, clase="Media", prob=(0.30, 0.49, 0.21), grupo=1, anomalia=True),
    dict(id=6, area=1.4747, perimetro=5.8887, pendiente=39.5, razon_relieve=0.3077, melton=0.4858,
         densidad=1.4228, torrencialidad=0.6781, cauce=1.3000, gravelius=1.3679, forma=0.9591,
         tc=11.9235, indice_manual=1.96, clase="Baja", prob=(0.58, 0.33, 0.09), grupo=2, anomalia=False),
    dict(id=7, area=1.0853, perimetro=5.0725, pendiente=58.3, razon_relieve=0.2752, melton=0.6251,
         densidad=2.5684, torrencialidad=0.9214, cauce=2.1802, gravelius=1.3735, forma=0.2415,
         tc=11.9235, indice_manual=2.12, clase="Alta", prob=(0.08, 0.31, 0.61), grupo=3, anomalia=False),
    dict(id=8, area=2.4155, perimetro=9.1234, pendiente=42.5, razon_relieve=0.1579, melton=1.2433,
         densidad=1.2363, torrencialidad=0.4140, cauce=5.0654, gravelius=1.6560, forma=0.2514,
         tc=28.2601, indice_manual=2.12, clase="Media", prob=(0.19, 0.55, 0.26), grupo=2, anomalia=False),
]

# Ilustrativos (valor fijo del boceto): precipitación máxima diaria y cobertura boscosa.
PRECIP_MAX_DIARIA_MM = 92.0


def cobertura_boscosa_pct(u):
    return 65.0 if u["forma"] > 0.5 else 38.0


# ---------------------------------------------------------------- geometrías esquemáticas
# Polígonos del mapa esquemático del boceto (coordenadas SVG de 640 x 420), convertidos a
# longitud/latitud sobre un rectángulo cercano a Pamplona. NO son los límites reales:
# se reemplazan por las geometrías de PostGIS cuando el Área 1 las entregue.
_POLIGONOS_SVG = {
    3: "50,335 90,270 130,242 150,305",
    1: "150,305 130,242 170,215 260,170 250,265",
    2: "250,265 260,170 350,120 350,215",
    7: "350,215 350,120 440,80 450,165",
    8: "450,165 440,80 530,60 585,90 595,140 560,190 470,235",
    4: "50,335 150,305 160,377 120,385 70,370",
    5: "150,305 250,265 250,348 200,370 160,377",
    6: "250,265 350,215 380,285 290,330 250,348",
    0: "350,215 450,165 470,235 380,285",
}
_LON0, _LAT0 = -72.670, 7.400  # esquina noroccidental del rectángulo de ejemplo
_ANCHO_GRADOS, _ALTO_GRADOS = 0.040, 0.026


def svg_a_lonlat(x, y):
    """Convierte un punto del dibujo esquemático (x, y) a [longitud, latitud] (EPSG:4326)."""
    return [round(_LON0 + x / 640 * _ANCHO_GRADOS, 6), round(_LAT0 - y / 420 * _ALTO_GRADOS, 6)]


def poligono_geojson(id_unidad):
    puntos = [tuple(map(float, par.split(","))) for par in _POLIGONOS_SVG[id_unidad].split()]
    anillo = [svg_a_lonlat(x, y) for x, y in puntos]
    anillo.append(anillo[0])  # GeoJSON exige el anillo cerrado
    return {"type": "Polygon", "coordinates": [anillo]}


# ---------------------------------------------------------------- eventos históricos
# Los tres eventos de La Piñuela (informe, sección 1.1). La posición es esquemática.
EVENTOS = [
    dict(id=1, unidad_id=2, tipo="creciente", fecha="2011", fuente="SIT-NORTE",
         descripcion="Creciente súbita de la quebrada La Piñuela", x=292, y=222),
    dict(id=2, unidad_id=2, tipo="remocion", fecha="2025-09", fuente="Alcaldía de Pamplona",
         descripcion="Remoción en masa en la ladera norte", x=318, y=178),
    dict(id=3, unidad_id=2, tipo="avenida", fecha="2026-04", fuente="Unidad de Gestión del Riesgo",
         descripcion="Avenida torrencial con arrastre de material", x=270, y=240),
]

# ---------------------------------------------------------------- explicabilidad (SHAP)
ETIQUETAS_VARIABLES = {
    "melton": "Índice de Melton",
    "pendiente_media": "Pendiente media",
    "razon_relieve": "Razón de relieve",
    "densidad_drenaje": "Densidad de drenaje",
    "coef_torrencialidad": "Coef. torrencialidad",
    "gravelius": "Gravelius (Kc)",
    "factor_forma": "Factor de forma (Rf)",
    "tc_kirpich_min": "Tiempo de concentración",
    "long_cauce_km": "Long. cauce principal",
    "dist_remocion_m": "Dist. a remoción en masa",
    "precip_max_diaria_mm": "Precip. máx. diaria",
    "cobertura_boscosa_pct": "Cobertura boscosa",
}

# SHAP de La Piñuela tomado del boceto; las demás unidades se calculan con la fórmula de
# juguete del boceto (ver servicios.shap_unidad).
SHAP_LA_PINUELA = {
    "melton": 0.17,
    "dist_remocion_m": 0.12,
    "pendiente_media": 0.09,
    "densidad_drenaje": 0.07,
    "precip_max_diaria_mm": 0.05,
    "cobertura_boscosa_pct": -0.08,
    "factor_forma": -0.03,
    "tc_kirpich_min": 0.02,
}

# Peso del método manual (Excel, columna «Peso %») frente a la importancia SHAP media
# normalizada (ilustrativa, del boceto).
IMPORTANCIA = [
    ("melton", 0.18, 0.24),
    ("pendiente_media", 0.10, 0.16),
    ("razon_relieve", 0.12, 0.07),
    ("densidad_drenaje", 0.10, 0.13),
    ("coef_torrencialidad", 0.08, 0.05),
    ("gravelius", 0.13, 0.06),
    ("factor_forma", 0.12, 0.05),
    ("tc_kirpich_min", 0.12, 0.11),
    ("long_cauce_km", 0.05, 0.03),
]

# ---------------------------------------------------------------- modelos
# Métricas ilustrativas del boceto. Orden de la matriz de confusión: Baja, Media, Alta.
MODELOS_BASE = [
    dict(id=1, algoritmo="regresion_logistica", nombre="Regresión logística", version="v1.0",
         fecha="2026-10-12T09:00:00", f1=(0.64, 0.60, 0.50), f1_macro=0.58, auc=0.74,
         matriz=[[2, 2, 0], [2, 2, 1], [1, 1, 2]],
         hiperparametros={"C": 1.0, "class_weight": "balanced", "semilla": 42}),
    dict(id=2, algoritmo="random_forest", nombre="Random Forest", version="v1.1",
         fecha="2026-10-14T09:00:00", f1=(0.72, 0.66, 0.66), f1_macro=0.68, auc=0.82,
         matriz=[[3, 1, 0], [1, 3, 1], [0, 2, 2]],
         hiperparametros={"n_estimators": 300, "max_depth": 6, "class_weight": "balanced", "semilla": 42}),
    dict(id=3, algoritmo="xgboost", nombre="XGBoost", version="v1.2",
         fecha="2026-10-16T09:00:00", f1=(0.74, 0.69, 0.70), f1_macro=0.71, auc=0.85,
         matriz=[[3, 1, 0], [1, 3, 1], [0, 1, 3]],
         hiperparametros={"n_estimators": 200, "max_depth": 4, "learning_rate": 0.1, "semilla": 42}),
]
MODELO_ACTIVO_INICIAL = 3

# ---------------------------------------------------------------- series de tiempo
# Estación de la que se toma la lluvia (tarea 1.4). La serie que sirve la API es sintética.
ESTACION = dict(codigo="16015020", nombre="Estación IDEAM 16015020", fuente="IDEAM")

# ---------------------------------------------------------------- usuarios de prueba
# Cuentas de demostración, sin datos reales. Las contraseñas se cifran con bcrypt (RNF-03).
_USUARIOS_CLAVES = [
    ("admin@siat.local", "Administrador de prueba", "admin", "admin123"),
    ("analista@siat.local", "Analista de prueba", "analista", "analista123"),
    ("consulta@siat.local", "Usuario de consulta de prueba", "consulta", "consulta123"),
]
USUARIOS = {
    correo: dict(
        correo=correo,
        nombre=nombre,
        rol=rol,
        hash_clave=bcrypt.hashpw(clave.encode(), bcrypt.gensalt(rounds=4)).decode(),
    )
    for correo, nombre, rol, clave in _USUARIOS_CLAVES
}
