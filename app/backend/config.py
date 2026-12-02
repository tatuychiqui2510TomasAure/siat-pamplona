"""Configuración del backend. Todo se puede cambiar con variables de entorno."""
import os

# En modo demo la API responde con datos de ejemplo (app/backend/datos_demo.py)
# y marca cada respuesta con la cabecera X-Datos-Demo: true.
MODO_DEMO = os.getenv("SIAT_MODO_DEMO", "1") == "1"

# Clave para firmar los tokens JWT. El valor por defecto es SOLO para desarrollo:
# en un despliegue real se define SIAT_SECRET_KEY en el archivo .env (no se sube a Git).
SECRET_KEY = os.getenv("SIAT_SECRET_KEY", "clave-solo-para-desarrollo-no-usar-en-produccion")
ALGORITMO_JWT = "HS256"
MINUTOS_TOKEN = int(os.getenv("SIAT_MINUTOS_TOKEN", "60"))

# Orígenes del frontend que pueden llamar a la API desde el navegador (CORS).
# 5173 es el puerto por defecto de Vite; 3000 el de otros servidores de desarrollo.
ORIGENES_CORS = [
    origen.strip()
    for origen in os.getenv(
        "SIAT_CORS_ORIGENES", "http://localhost:5173,http://localhost:3000"
    ).split(",")
    if origen.strip()
]

# Tamaño máximo de un archivo de carga (la interfaz anuncia 200 MB).
MAX_BYTES_CARGA = 200 * 1024 * 1024

# Estación IDEAM de la que se toma la precipitación (docs/TAREAS.md, tarea 1.4).
CODIGO_ESTACION = "16015020"
