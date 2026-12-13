"""Lógica del backend. Las rutas (rutas/*.py) solo reciben la petición y llaman aquí.

Por ahora todo sale de datos_demo.py. Cuando estén listos la base de datos (3A.2) y el
modelo del Área 2, se cambia SOLO este archivo: las rutas y los esquemas (el contrato con
el frontend) quedan iguales. Los puntos de cambio están marcados con «TODO(real)».
"""
import copy
import csv
import datetime as dt
import io
import math
import os
import random

from fastapi import HTTPException

from app.backend import config
from app.backend import datos_demo

if config.MODO_DEMO:
    demo = datos_demo
else:  # SIAT_MODO_DEMO=0: datos y modelo reales del Área 2 (models/api/datos_reales.json)
    from app.backend import datos_reales as demo
from app.backend.esquemas import Clase

CLASES = ("Baja", "Media", "Alta")  # orden fijo de probabilidades y de la matriz de confusión
CAMPOS_SIMULABLES = (
    "pendiente_media",
    "melton",
    "densidad_drenaje",
    "precip_max_diaria_mm",
    "cobertura_boscosa_pct",
)

# ---------------------------------------------------------------- estado en memoria
# TODO(real): modelos, cargas y predicciones pasan a las tablas MODELO, CARGA y PREDICCION.
_modelos: list[dict] = []
_cargas: dict[int, dict] = {}
_contadores = {"carga": 1, "tarea_entrenamiento": 1}


def reiniciar_estado() -> None:
    """Deja el estado de ejemplo como al arrancar (lo usan las pruebas)."""
    _modelos.clear()
    for m in copy.deepcopy(demo.MODELOS_BASE):
        m["estado"] = "listo"
        m["activo"] = m["id"] == demo.MODELO_ACTIVO_INICIAL
        _modelos.append(m)
    if hasattr(demo, "restaurar"):
        demo.restaurar()
    _cargas.clear()
    _contadores["carga"] = 1
    _contadores["tarea_entrenamiento"] = 1


reiniciar_estado()


def _no_existe(que: str, id_) -> HTTPException:
    return HTTPException(404, f"{que} {id_} no existe")


# ---------------------------------------------------------------- unidades
def clase_manual(indice: float) -> str:
    """Rangos del método de ponderación manual (Excel, hoja «suceptibilidad»)."""
    if indice <= 1.75:
        return "Baja"
    return "Media" if indice < 3.75 else "Alta"


def codigo_unidad(u: dict) -> str:
    return u.get("codigo") or f"MC-{u['id']}"


def nombre_unidad(u: dict) -> str:
    base = f"Unidad {u['codigo']}" if u.get("codigo") else f"Microcuenca {u['id']}"
    apodo = u.get("apodo")
    return f"{base} · {apodo}" if apodo else base


def _probabilidades(u: dict) -> dict:
    # TODO(real): leer la fila de PREDICCION del modelo activo para esta unidad.
    return dict(zip(CLASES, u["prob"]))


def obtener_unidad(id_unidad: int) -> dict:
    for u in demo.UNIDADES:
        if u["id"] == id_unidad:
            return u
    raise _no_existe("La unidad", id_unidad)


def modelo_activo() -> dict:
    return next(m for m in _modelos if m["activo"])


def _atributos_morfometricos(u: dict) -> dict:
    return dict(
        area_km2=u["area"],
        perimetro_km=u["perimetro"],
        melton=u["melton"],
        razon_relieve=u["razon_relieve"],
        pendiente_media=u["pendiente"],
        gravelius=u["gravelius"],
        factor_forma=u["forma"],
        densidad_drenaje=u["densidad"],
        coef_torrencialidad=u["torrencialidad"],
        long_cauce_km=u["cauce"],
        tc_kirpich_min=u["tc"],
    )


def _atributos_simulables(u: dict) -> dict:
    return dict(
        pendiente_media=u["pendiente"],
        melton=u["melton"],
        densidad_drenaje=u["densidad"],
        precip_max_diaria_mm=demo.PRECIP_MAX_DIARIA_MM,
        cobertura_boscosa_pct=demo.cobertura_boscosa_pct(u),
    )


def coleccion_unidades(clase: Clase | None = None, cuenca: str | None = None) -> dict:
    """GeoJSON con las unidades, su clase predicha y su probabilidad (GET /api/unidades)."""
    modelo = modelo_activo()
    features = []
    for u in demo.UNIDADES:
        if clase is not None and u["clase"] != clase.value:
            continue
        if cuenca is not None and cuenca.strip().lower() != demo.CUENCA.lower():
            continue
        probs = _probabilidades(u)
        features.append(
            {
                "id": u["id"],
                "geometry": demo.poligono_geojson(u["id"]),  # TODO(real): ST_AsGeoJSON(ST_Transform(geom, 4326))
                "properties": {
                    "id": u["id"],
                    "codigo": codigo_unidad(u),
                    "nombre": nombre_unidad(u),
                    "cuenca": demo.CUENCA,
                    "clase_predicha": u["clase"],
                    "probabilidades": probs,
                    "prob_alta": probs["Alta"],
                    "clase_manual": clase_manual(u["indice_manual"]),
                    "indice_manual": u["indice_manual"],
                    "modelo_version": modelo["version"],
                },
            }
        )
    return {
        "features": features,
        "meta": {
            "total_unidades": len(features),
            "unidades_alta": sum(f["properties"]["clase_predicha"] == "Alta" for f in features),
            "modelo_version": modelo["version"],
            "f1_macro": modelo["f1_macro"],
            "geometria_esquematica": getattr(demo, "GEOMETRIA_ESQUEMATICA", True),
        },
    }


def shap_unidad(u: dict) -> dict:
    """Contribución de cada variable a la probabilidad de clase Alta.

    TODO(real): leer PREDICCION.shap (jsonb) o calcular con shap.TreeExplainer (Área 2).
    """
    if "shap" in u:  # modo real: SHAP del modelo final (8 variables de mayor aporte)
        valores = dict(sorted(u["shap"].items(), key=lambda kv: abs(kv[1]), reverse=True)[:8])
    elif u["id"] == 2:  # La Piñuela
        valores = dict(demo.SHAP_LA_PINUELA)
    else:  # fórmula de juguete del boceto de la interfaz
        s = u["prob"][2] - 0.3
        valores = {
            "melton": (u["melton"] - 0.6) * 0.15,
            "pendiente_media": (u["pendiente"] - 44) * 0.006,
            "densidad_drenaje": (u["densidad"] - 1.9) * 0.05,
            "dist_remocion_m": s * 0.2,
            "precip_max_diaria_mm": 0.02,
            "cobertura_boscosa_pct": -0.04 - (0.04 if u["forma"] > 0.5 else 0),
            "factor_forma": (u["forma"] - 0.3) * -0.08,
            "tc_kirpich_min": (10 - u["tc"]) * 0.003,
        }
    contribuciones = [
        {"variable": k, "etiqueta": demo.ETIQUETAS_VARIABLES[k], "shap": round(v, 4)} for k, v in valores.items()
    ]
    contribuciones.sort(key=lambda c: abs(c["shap"]), reverse=True)
    return {"clase_explicada": "Alta", "contribuciones": contribuciones}


def ficha_unidad(id_unidad: int) -> dict:
    """Ficha de una unidad: atributos, predicción, SHAP y método manual (GET /api/unidades/{id})."""
    u = obtener_unidad(id_unidad)
    probs = _probabilidades(u)
    return {
        "id": u["id"],
        "codigo": codigo_unidad(u),
        "nombre": nombre_unidad(u),
        "cuenca": demo.CUENCA,
        "atributos": _atributos_morfometricos(u),
        "ambientales": {
            "precip_max_diaria_mm": demo.PRECIP_MAX_DIARIA_MM,
            "cobertura_boscosa_pct": demo.cobertura_boscosa_pct(u),
        },
        "prediccion": {
            "clase_predicha": u["clase"],
            "probabilidades": probs,
            "modelo_version": modelo_activo()["version"],
        },
        "shap": shap_unidad(u),
        "metodo_manual": {"indice": u["indice_manual"], "clase": clase_manual(u["indice_manual"])},
        "eventos": [
            {k: e[k] for k in ("id", "unidad_id", "tipo", "fecha", "fuente", "descripcion")}
            for e in demo.EVENTOS
            if e["unidad_id"] == id_unidad
        ],
    }


def eventos_geojson() -> dict:
    return {
        "features": [
            {
                "id": e["id"],
                "geometry": {
                    "type": "Point",
                    "coordinates": e.get("coordenadas") or demo.svg_a_lonlat(e["x"], e["y"]),
                },
                "properties": {k: e[k] for k in ("unidad_id", "tipo", "fecha", "fuente", "descripcion")},
            }
            for e in demo.EVENTOS
        ]
    }


# ---------------------------------------------------------------- modelos
def _modelo_out(m: dict) -> dict:
    return {
        "id": m["id"],
        "algoritmo": m["algoritmo"],
        "nombre": m["nombre"],
        "version": m["version"],
        "estado": m["estado"],
        "activo": m["activo"],
        "fecha": m["fecha"],
        "f1_por_clase": dict(zip(CLASES, m["f1"])),
        "f1_macro": m["f1_macro"],
        "auc": m["auc"],
        "matriz_confusion": m["matriz"],
        "hiperparametros": m["hiperparametros"],
    }


def listar_modelos() -> list[dict]:
    return [_modelo_out(m) for m in _modelos]


def entrenar_modelos(algoritmos, semilla: int, balanceo: str, n_particiones: int) -> dict:
    """Simula el entrenamiento: crea modelos nuevos con métricas de ejemplo.

    TODO(real): lanzar la tarea en segundo plano (BackgroundTasks o una cola), responder
    «en_cola» y dejar los modelos en estado «entrenando» hasta que termine (Área 2).
    """
    id_tarea = _contadores["tarea_entrenamiento"]
    _contadores["tarea_entrenamiento"] += 1
    nuevos = []
    for algoritmo in algoritmos:
        plantilla = next(m for m in demo.MODELOS_BASE if m["algoritmo"] == algoritmo.value)
        nuevo = copy.deepcopy(plantilla)
        nuevo["id"] = max(m["id"] for m in _modelos) + 1
        nuevo["version"] = f"v1.{max(int(m['version'].split('.')[1]) for m in _modelos) + 1}"
        nuevo["fecha"] = dt.datetime.now().isoformat(timespec="seconds")
        nuevo["estado"] = "listo"
        nuevo["activo"] = False
        nuevo["hiperparametros"] = {
            **nuevo["hiperparametros"],
            "semilla": semilla,
            "balanceo": balanceo,
            "n_particiones": n_particiones,
        }
        _modelos.append(nuevo)
        nuevos.append(nuevo["id"])
    return {"id_tarea": id_tarea, "estado": "completada", "modelos": nuevos}


def registrar_modelo(m: dict) -> None:
    """Agrega a la lista un modelo entrenado afuera (reentrenamiento con reportes ciudadanos)."""
    _modelos[:] = [x for x in _modelos if x["id"] != m["id"]] + [m]


def activar_modelo(id_modelo: int) -> dict:
    """Marca el modelo activo y, en modo real, recalcula la predicción y el SHAP de todas las unidades
    con ese modelo (el mapa, la ficha, la importancia y el simulador pasan a usarlo). En modo demo solo
    cambia la marca. El cambio vive mientras corre la API: al reiniciar vuelve el modelo final."""
    elegido = next((m for m in _modelos if m["id"] == id_modelo), None)
    if elegido is None:
        raise _no_existe("El modelo", id_modelo)
    if hasattr(demo, "aplicar_modelo"):
        demo.aplicar_modelo(elegido)
    for m in _modelos:
        m["activo"] = m is elegido
    return {"modelo": _modelo_out(elegido), "predicciones_recalculadas": len(demo.UNIDADES)}


def importancia_variables(id_modelo: int) -> list[dict]:
    if not any(m["id"] == id_modelo for m in _modelos):
        raise _no_existe("El modelo", id_modelo)
    filas = [
        {
            "variable": v,
            "etiqueta": demo.ETIQUETAS_VARIABLES[v],
            "peso_manual": manual,
            "shap_medio_normalizado": shap,
        }
        for v, manual, shap in demo.IMPORTANCIA
    ]
    return sorted(filas, key=lambda f: f["shap_medio_normalizado"], reverse=True)


# ---------------------------------------------------------------- simulación de escenarios
def _clase_de(probs: dict) -> str:
    return max(probs, key=probs.get)


def motor_simulacion(a: dict) -> dict:
    """Modelo logístico de juguete, el mismo del boceto de la interfaz.

    TODO(real): reemplazar por predecir(modelo, filas) de src/modelo/predecir.py. Ahí hay que
    traducir los nombres de la API a las columnas de CONTRATOS.md (p. ej. pendiente_media ->
    pendiente_media_pct, tc_kirpich_min -> tc_min) y completar con los atributos de la unidad.
    """
    z = (
        -5.6
        + 0.045 * a["pendiente_media"]
        + 1.9 * a["melton"]
        + 0.35 * a["densidad_drenaje"]
        + 0.018 * a["precip_max_diaria_mm"]
        - 0.022 * a["cobertura_boscosa_pct"]
    )
    p_alta = 1 / (1 + math.exp(-z))
    p_baja = 1 / (1 + math.exp(z + 1.6))
    p_media = max(0.0, 1 - p_alta - p_baja)
    return {"Baja": round(p_baja, 4), "Media": round(p_media, 4), "Alta": round(p_alta, 4)}


def simular(id_unidad: int | None, cambios: dict) -> dict:
    """Recalcula la predicción con atributos modificados (POST /api/prediccion/simular)."""
    if id_unidad is not None:
        base_attrs = _atributos_simulables(obtener_unidad(id_unidad))
        usados = {**base_attrs, **cambios}
    else:
        faltan = [c for c in CAMPOS_SIMULABLES if c not in cambios]
        if faltan:
            raise HTTPException(
                422, "Sin id_unidad hay que enviar todos los atributos. Faltan: " + ", ".join(faltan)
            )
        base_attrs, usados = None, dict(cambios)

    motor = (lambda a: demo.predecir_escenario(a, id_unidad)) if hasattr(demo, "predecir_escenario") else motor_simulacion
    escenario = motor(usados)
    resultado = {
        "id_unidad": id_unidad,
        "modelo_version": modelo_activo()["version"],
        "atributos_usados": usados,
        "base": None,
        "escenario": {"clase_predicha": _clase_de(escenario), "probabilidades": escenario},
        "diferencia_puntos": None,
    }
    if base_attrs is not None:
        base = motor(base_attrs)
        resultado["base"] = {"clase_predicha": _clase_de(base), "probabilidades": base}
        resultado["diferencia_puntos"] = {c: round((escenario[c] - base[c]) * 100, 1) for c in CLASES}
    return resultado


# ---------------------------------------------------------------- agrupamiento
def clusters() -> dict:
    """Modo real: k-means sobre el terreno, k por silueta (src/modelo/agrupamiento.py, Área 2).
    TODO(real): leer la tabla CLUSTER cuando exista la base de datos."""
    if hasattr(demo, "CLUSTERS"):
        return {
            **demo.CLUSTERS,
            "unidades": [
                {"id_unidad": u["id"], "grupo": u["grupo"], "es_anomalia": u["anomalia"]} for u in demo.UNIDADES
            ],
        }
    grupos = {}
    for u in demo.UNIDADES:
        grupos.setdefault(u["grupo"], []).append(u)
    return {
        "algoritmo": "kmeans",
        "k": len(grupos),
        "silueta": 0.42,
        "grupos": [
            {
                "grupo": g,
                "n_unidades": len(us),
                "prob_alta_media": round(sum(u["prob"][2] for u in us) / len(us), 3),
                "area_media_km2": round(sum(u["area"] for u in us) / len(us), 3),
                "pendiente_media": round(sum(u["pendiente"] for u in us) / len(us), 1),
            }
            for g, us in sorted(grupos.items())
        ],
        "unidades": [
            {"id_unidad": u["id"], "grupo": u["grupo"], "es_anomalia": u["anomalia"]} for u in demo.UNIDADES
        ],
    }


# ---------------------------------------------------------------- carga y validación de datos
_EXTENSIONES = {
    "unidades": {".geojson", ".json", ".zip"},  # GeoJSON o Shapefile comprimido
    "dem": {".tif", ".tiff"},
    "eventos": {".csv", ".geojson", ".json"},
    "lluvia": {".csv"},
}


def registrar_carga(tipo: str, nombre_archivo: str | None, tamano: int) -> dict:
    """Registra la carga y prepara el resultado de la validación (POST /api/datos/carga).

    En modo demo no se lee el contenido: solo se revisan extensión y tamaño.
    TODO(real): guardar el archivo y lanzar la validación como tarea en segundo plano
    (columnas obligatorias, rangos, faltantes y reproyección a EPSG:9377, RF-03).
    """
    if tamano > config.MAX_BYTES_CARGA:
        raise HTTPException(413, "El archivo supera el máximo de 200 MB")
    nombre = os.path.basename(nombre_archivo or "") or "sin_nombre"
    extension = os.path.splitext(nombre.lower())[1]
    errores, advertencias = [], []
    if extension not in _EXTENSIONES[tipo]:
        validas = ", ".join(sorted(_EXTENSIONES[tipo]))
        errores.append(
            {"codigo": "FORMATO_NO_VALIDO", "mensaje": f"Un archivo de tipo «{tipo}» debe ser {validas}."}
        )
    if tamano == 0:
        errores.append({"codigo": "ARCHIVO_VACIO", "mensaje": "El archivo no tiene contenido."})
    if not errores:
        advertencias.append(
            {"codigo": "VALIDACION_SIMULADA", "mensaje": "Modo demo: solo se revisó el formato, no el contenido."}
        )
    id_carga = _contadores["carga"]
    _contadores["carga"] += 1
    _cargas[id_carga] = {
        "id": id_carga,
        "tipo": tipo,
        "archivo": nombre,
        "tamano_bytes": tamano,
        "informe": {"errores": errores, "advertencias": advertencias, "crs_destino": "EPSG:9377"},
        "estado_final": "con_errores" if errores else "completada",
        "consultas": 0,
        "fecha": dt.datetime.now().isoformat(timespec="seconds"),
    }
    return {"id_tarea": id_carga, "estado": "pendiente"}


def consultar_carga(id_carga: int) -> dict:
    """Estado de la validación. En demo, la 1.ª consulta dice «validando» y las siguientes el resultado final,
    para que el frontend pruebe el sondeo (polling) que tendrá con la tarea en segundo plano."""
    c = _cargas.get(id_carga)
    if c is None:
        raise _no_existe("La carga", id_carga)
    c["consultas"] += 1
    terminada = c["consultas"] > 1
    return {
        "id": c["id"],
        "tipo": c["tipo"],
        "archivo": c["archivo"],
        "tamano_bytes": c["tamano_bytes"],
        "estado": c["estado_final"] if terminada else "validando",
        "informe": c["informe"] if terminada else None,
        "fecha": c["fecha"],
    }


# ---------------------------------------------------------------- series de tiempo (precipitación)
_PROB_LLUVIA_MES = {1: .25, 2: .30, 3: .45, 4: .60, 5: .60, 6: .40, 7: .30, 8: .35, 9: .50, 10: .65, 11: .60, 12: .35}
MAX_DIAS_SERIE_DIARIA = 3660  # unos 10 años


def _lluvia_diaria_mm(dia: dt.date) -> float:
    """Lluvia sintética y reproducible (régimen bimodal: picos en abril-mayo y octubre-noviembre).

    TODO(real): consultar la tabla PRECIPITACION de la estación 16015020 (IDEAM).
    """
    if hasattr(demo, "lluvia_diaria_mm"):  # modo real: estación ISER Pamplona
        valor = demo.lluvia_diaria_mm(dia)
        return 0.0 if valor is None else round(valor, 1)
    rng = random.Random(dia.toordinal())
    if rng.random() > _PROB_LLUVIA_MES[dia.month]:
        return 0.0
    return round(rng.expovariate(1 / 6.0), 1)


def serie_precipitacion(codigo: str, desde: dt.date, hasta: dt.date, agregacion: str) -> dict:
    if codigo != demo.ESTACION["codigo"]:
        raise _no_existe("La estación", codigo)
    if desde > hasta:
        raise HTTPException(422, "«desde» no puede ser posterior a «hasta»")
    n_dias = (hasta - desde).days + 1
    if agregacion == "diaria" and n_dias > MAX_DIAS_SERIE_DIARIA:
        raise HTTPException(422, f"Una serie diaria admite como máximo {MAX_DIAS_SERIE_DIARIA} días; use agregacion=mensual")

    diarios = [(d, _lluvia_diaria_mm(d)) for d in (desde + dt.timedelta(days=i) for i in range(n_dias))]
    if agregacion == "diaria":
        puntos = [{"fecha": d.isoformat(), "valor_mm": v} for d, v in diarios]
    else:
        por_mes: dict[str, float] = {}
        for d, v in diarios:
            clave = f"{d.year:04d}-{d.month:02d}"
            por_mes[clave] = round(por_mes.get(clave, 0.0) + v, 1)
        puntos = [{"fecha": k, "valor_mm": v} for k, v in por_mes.items()]
    valores = [p["valor_mm"] for p in puntos]
    return {
        "estacion": demo.ESTACION,
        "agregacion": agregacion,
        "desde": desde,
        "hasta": hasta,
        "serie": puntos,
        "resumen": {"n_puntos": len(puntos), "total_mm": round(sum(valores), 1), "maximo_mm": max(valores)},
    }


# ---------------------------------------------------------------- reportes
def reporte_csv() -> str:
    """Tabla CSV de las unidades con su predicción (RF-13)."""
    campos = [
        "id", "codigo", "nombre", "cuenca", "clase_predicha", "prob_baja", "prob_media", "prob_alta",
        "clase_manual", "indice_manual", "modelo_version",
    ]
    morfo = list(_atributos_morfometricos(demo.UNIDADES[0]))
    salida = io.StringIO()
    escritor = csv.DictWriter(salida, fieldnames=campos + morfo, lineterminator="\n")
    escritor.writeheader()
    for f in coleccion_unidades()["features"]:
        p = f["properties"]
        fila = {c: p[c] for c in ("id", "codigo", "nombre", "cuenca", "clase_predicha", "clase_manual",
                                  "indice_manual", "modelo_version")}
        fila.update(prob_baja=p["probabilidades"]["Baja"], prob_media=p["probabilidades"]["Media"],
                    prob_alta=p["probabilidades"]["Alta"])
        fila.update(_atributos_morfometricos(obtener_unidad(p["id"])))
        escritor.writerow(fila)
    return salida.getvalue()
