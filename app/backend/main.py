"""Área 3A: API de SIAT-Pamplona."""
from fastapi import FastAPI

app = FastAPI(title="SIAT-Pamplona")


@app.get("/salud")
def salud():
    return {"estado": "ok"}
