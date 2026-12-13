"""Asistente del SIAT: un agente de LangChain con Gemini que responde con datos reales del sistema.

Sigue lo visto en clase (notebooks NB03 y NB07 de "Apis clase"):
- No se entrena ni se hace fine-tuning de Gemini. El modelo recibe por contexto (system prompt) qué es
  el sistema, las métricas del modelo y la unidad que el usuario está viendo, y consulta el resto con
  herramientas que leen los mismos datos de la API. Así responde con números reales y no inventa.
- Middleware: modelo de respaldo si el principal está saturado y límite de llamadas por pregunta.

Configuración en .env (no se sube a Git):
    GOOGLE_API_KEY=...                        # llave gratis de https://aistudio.google.com/apikey
    SIAT_LLM_MODELO=gemini-3.5-flash          # opcional
    SIAT_LLM_RESPALDO=gemini-3.5-flash-lite   # opcional
"""
from __future__ import annotations

import json
import os
import time
from collections import deque
from functools import lru_cache
from pathlib import Path

from fastapi import HTTPException

RAIZ = Path(__file__).resolve().parents[2]
MODELO = "gemini-3.5-flash"
RESPALDO = "gemini-3.5-flash-lite"
MAX_POR_MINUTO = 15  # cuida la cuota gratis de Gemini


def _env(nombre: str, defecto: str | None = None) -> str | None:
    if os.getenv(nombre):
        return os.environ[nombre].strip()
    archivo = RAIZ / ".env"
    if archivo.exists():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith(f"{nombre}="):
                return linea.split("=", 1)[1].strip() or defecto
    return defecto


# ------------------------------------------------------------------ herramientas

def _unidad_por_codigo(codigo: str) -> dict:
    from app.backend import servicios

    codigo = codigo.strip().upper()
    numero = int("".join(c for c in codigo if c.isdigit()) or -1)
    return servicios.obtener_unidad(numero)


def _herramientas():
    from langchain.tools import tool

    from app.backend import servicios

    @tool
    def ficha_unidad(codigo: str) -> str:
        """Datos de una unidad de análisis: clase predicha y probabilidades, morfometría, cobertura,
        eventos registrados, método manual y las variables que más empujan su riesgo (SHAP).
        `codigo` es como U0282 o 282."""
        try:
            u = _unidad_por_codigo(codigo)
        except HTTPException:
            return f"No existe la unidad {codigo}."
        shap = sorted((u.get("shap") or {}).items(), key=lambda kv: abs(kv[1]), reverse=True)[:6]
        return json.dumps({
            "codigo": u.get("codigo"), "clase_predicha": u["clase"],
            "probabilidades": dict(zip(["Baja", "Media", "Alta"], u["prob"])),
            "etiqueta_observada": u.get("etiqueta_real"), "eventos_registrados": u.get("n_eventos"),
            "metodo_manual": {"indice": u.get("indice_manual")},
            "en_monteadentro": u.get("en_monteadentro"),
            "morfometria": {"area_km2": u.get("area"), "pendiente_media_pct": u.get("pendiente"),
                            "melton": u.get("melton"), "densidad_drenaje": u.get("densidad"),
                            "tc_min": u.get("tc"), "gravelius": u.get("gravelius")},
            "cobertura_boscosa_pct": u.get("cobertura_boscosa_pct"),
            "shap_mayor_aporte_a_Alta": dict(shap),
            "grupo_kmeans": u.get("grupo"), "anomalia_kmeans": u.get("anomalia"),
        }, ensure_ascii=False, default=str)

    @tool
    def ranking_unidades(clase: str = "Alta", cuantas: int = 10) -> str:
        """Unidades ordenadas por probabilidad de clase Alta. `clase` filtra por clase predicha
        (Baja, Media, Alta o Todas). Sirve para preguntas como '¿cuáles son las más peligrosas?'."""
        us = [u for u in servicios.demo.UNIDADES if clase == "Todas" or u["clase"] == clase]
        us.sort(key=lambda u: u["prob"][2], reverse=True)
        return json.dumps([{"codigo": u.get("codigo"), "clase": u["clase"], "prob_alta": round(u["prob"][2], 3),
                            "eventos": u.get("n_eventos")} for u in us[:max(1, min(cuantas, 30))]],
                          ensure_ascii=False)

    @tool
    def metricas_modelo() -> str:
        """Métricas del modelo activo con validación cruzada espacial (GroupKFold por microcuenca):
        F1 por clase, F1 macro, AUC, matriz de confusión, y la lista de modelos comparados."""
        return json.dumps({"modelos": servicios.listar_modelos(), "final": _modelo_final()},
                          ensure_ascii=False, default=str)

    @tool
    def importancia_variables() -> str:
        """Importancia global de cada variable (SHAP medio normalizado) frente al peso del método manual."""
        activo = servicios.modelo_activo()
        return json.dumps(servicios.importancia_variables(activo["id"]), ensure_ascii=False)

    @tool
    def diccionario_variables(variable: str = "") -> str:
        """Qué significa cada variable del dataset, su unidad y su fuente. Con `variable` vacía
        devuelve todo el diccionario."""
        texto = (RAIZ / "data" / "processed" / "diccionario_variables.md").read_text(encoding="utf-8")
        if variable:
            filas = [l for l in texto.splitlines() if variable.lower() in l.lower()]
            return "\n".join(filas) or f"No encontré '{variable}' en el diccionario."
        return texto

    @tool
    def alerta_por_lluvia(codigo: str = "") -> str:
        """Alerta de hoy por lluvia (Open-Meteo, últimos 30 días y pronóstico de 7) y cómo se combina
        con la susceptibilidad. Con `codigo` da la de esa unidad; sin él, el resumen de todas."""
        from app.backend import monitoreo
        from src.modelo import alerta_lluvia

        try:
            datos = monitoreo.monitoreo(servicios.coleccion_unidades())
        except Exception as error:  # noqa: BLE001
            return f"No se pudo consultar el clima ahora: {error}"
        if codigo:
            try:
                id_ = _unidad_por_codigo(codigo)["id"]
            except HTTPException:
                return f"No existe la unidad {codigo}."
            u = next((x for x in datos["unidades"] if x["id_unidad"] == id_), None)
            return json.dumps(u, ensure_ascii=False) if u else "Sin datos de esa unidad."
        return json.dumps({"fecha": datos["fecha"], "conteo_alerta_hoy": datos["conteo_alerta_hoy"],
                           "matriz_susceptibilidad_x_lluvia": alerta_lluvia.MATRIZ,
                           "umbrales": alerta_lluvia.meta()["umbrales"]}, ensure_ascii=False)

    return [ficha_unidad, ranking_unidades, metricas_modelo, importancia_variables, diccionario_variables,
            alerta_por_lluvia]


@lru_cache(maxsize=1)
def _modelo_final() -> dict:
    m = json.loads((RAIZ / "models" / "modelo_final.json").read_text(encoding="utf-8"))
    return {"algoritmo": m["algoritmo"], "balanceo": m["balanceo"], "dataset": m["dataset"],
            "n_unidades": m["n_unidades"],
            "metricas": {k: v for k, v in m["metricas"].items() if k != "matriz_confusion"}}


# ------------------------------------------------------------------ contexto (system prompt)

SISTEMA = """Eres el asistente de SIAT-Pamplona, un sistema académico (Universidad de Pamplona, curso de
Sistemas Inteligentes) que estima la susceptibilidad a avenidas torrenciales y movimientos en masa en
{n} unidades de análisis de la cuenca alta del río Pamplonita, con foco en la subcuenca Monteadentro.

Cómo funciona el sistema:
- DÓNDE: un {algoritmo} con pesos de clase clasifica cada unidad en Baja, Media o Alta. Usa morfometría
  (pendiente, Melton, densidad de drenaje, Tc, Gravelius...), cobertura (ESA WorldCover), vías y
  zonas urbanas (OpenStreetMap) y litología (SGC). Las etiquetas salen de eventos reales de SIT-NORTE:
  0 eventos = Baja, 1 = Media, 2 o más = Alta. Validación cruzada espacial (GroupKFold por microcuenca).
  Métricas: F1 macro {f1:.2f}, AUC {auc:.2f}, recall de Alta {recall:.2f}.
- CUÁNDO: una regresión logística con lluvia acumulada (1, 3, 7, 15 y 30 días), humedad del suelo y
  estación del año da un nivel por lluvia (Verde, Amarillo, Naranja, Rojo). La alerta final cruza la
  susceptibilidad con ese nivel en una matriz.
- Limitaciones que debes mencionar cuando apliquen: pocos eventos (160 unidades, 18 en Alta), sesgo
  de reporte (hay más eventos registrados cerca del casco urbano y las vías), el modelo no es un
  pronóstico oficial: las alertas oficiales son del IDEAM, el SGC y la UNGRD.

Reglas:
1. Responde en español, claro y breve, para alguien que no es experto.
2. Usa las herramientas para cualquier número o dato de una unidad, del modelo o del clima. Nunca
   inventes cifras; si una herramienta no tiene el dato, dilo.
3. Si preguntan por qué una unidad tiene cierto riesgo, consulta su ficha y explica con las variables
   SHAP de mayor aporte, traduciendo cada variable a palabras simples.
4. Si la pregunta no tiene que ver con el sistema, el riesgo o la cuenca, dilo amablemente y vuelve al tema.
5. Ante una emergencia real, recomienda llamar al 123 o a la gestión del riesgo de Pamplona.
{unidad_actual}"""


def _contexto_unidad(id_unidad: int | None) -> str:
    if id_unidad is None:
        return ""
    from app.backend import servicios

    try:
        u = servicios.obtener_unidad(id_unidad)
    except HTTPException:
        return ""
    return (f"\nEl usuario está viendo la unidad {u.get('codigo')} (clase predicha {u['clase']}, "
            f"probabilidad de Alta {u['prob'][2]:.0%}). Si dice 'esta unidad', se refiere a ella.")


# ------------------------------------------------------------------ agente

@lru_cache(maxsize=1)
def _agente_base():
    from langchain.agents import create_agent
    from langchain.agents.middleware import ModelCallLimitMiddleware, ModelFallbackMiddleware
    from langchain_google_genai import ChatGoogleGenerativeAI

    llave = _env("GOOGLE_API_KEY")
    if not llave:
        raise HTTPException(503, "El asistente necesita GOOGLE_API_KEY en el archivo .env")
    # Pocos reintentos: si el modelo principal está saturado (503) se pasa rápido al de respaldo
    # en vez de esperar minutos reintentando.
    principal = ChatGoogleGenerativeAI(model=_env("SIAT_LLM_MODELO", MODELO), google_api_key=llave,
                                       temperature=0.2, max_retries=1, timeout=40)
    respaldo = ChatGoogleGenerativeAI(model=_env("SIAT_LLM_RESPALDO", RESPALDO), google_api_key=llave,
                                      temperature=0.2, max_retries=2, timeout=40)
    return create_agent, principal, [ModelFallbackMiddleware(respaldo),
                                     ModelCallLimitMiddleware(run_limit=8, exit_behavior="end")]


_llamadas: deque[float] = deque()


def _controlar_cuota():
    ahora = time.time()
    while _llamadas and ahora - _llamadas[0] > 60:
        _llamadas.popleft()
    if len(_llamadas) >= MAX_POR_MINUTO:
        raise HTTPException(429, "El asistente está recibiendo muchas preguntas. Intenta en un minuto.")
    _llamadas.append(ahora)


def _texto(contenido) -> str:
    if isinstance(contenido, str):
        return contenido
    if isinstance(contenido, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in contenido)
    return str(contenido)


def preguntar(pregunta: str, historial: list[dict] | None = None, id_unidad: int | None = None) -> dict:
    from langchain.messages import AIMessage, HumanMessage

    _controlar_cuota()
    create_agent, modelo, middleware = _agente_base()
    final = _modelo_final()
    sistema = SISTEMA.format(n=final["n_unidades"], algoritmo="Random Forest",
                             f1=final["metricas"]["f1_macro"], auc=final["metricas"]["auc"],
                             recall=final["metricas"]["recall_alta"], unidad_actual=_contexto_unidad(id_unidad))
    agente = create_agent(model=modelo, tools=_herramientas(), system_prompt=sistema, middleware=middleware)

    # El modelo no recuerda: la conversación se reenvía (últimos 10 mensajes, NB04).
    mensajes = []
    for m in (historial or [])[-10:]:
        clase = HumanMessage if m.get("rol") == "usuario" else AIMessage
        mensajes.append(clase(content=str(m.get("texto", ""))[:2000]))
    mensajes.append(HumanMessage(content=pregunta))

    try:
        resultado = agente.invoke({"messages": mensajes})
    except HTTPException:
        raise
    except Exception as error:  # noqa: BLE001 - cuota agotada, red, etc.
        texto = str(error)
        if "429" in texto or "RESOURCE_EXHAUSTED" in texto:
            raise HTTPException(429, "Se agotó la cuota gratis de Gemini por ahora. Intenta más tarde.") from error
        raise HTTPException(502, f"El asistente no pudo responder: {texto[:200]}") from error

    salida = resultado["messages"]
    usadas = [tc["name"] for m in salida if isinstance(m, AIMessage) for tc in (m.tool_calls or [])]
    respuesta = next((_texto(m.content) for m in reversed(salida) if isinstance(m, AIMessage) and _texto(m.content)),
                     "No pude generar una respuesta.")
    return {"respuesta": respuesta, "herramientas_usadas": usadas}
