"""GET /api/estaciones/{codigo}/precipitacion (serie de tiempo)."""

URL = "/api/estaciones/16015020/precipitacion"


def test_serie_diaria_tiene_un_punto_por_dia(cliente, h_consulta):
    r = cliente.get(URL, params={"desde": "2025-01-01", "hasta": "2025-01-31"}, headers=h_consulta)
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["estacion"]["codigo"] == "16015020"
    assert cuerpo["agregacion"] == "diaria"
    assert len(cuerpo["serie"]) == 31
    assert cuerpo["serie"][0]["fecha"] == "2025-01-01"
    assert cuerpo["resumen"]["n_puntos"] == 31
    assert all(p["valor_mm"] >= 0 for p in cuerpo["serie"])


def test_la_serie_es_reproducible(cliente, h_consulta):
    params = {"desde": "2024-03-01", "hasta": "2024-05-31"}
    assert cliente.get(URL, params=params, headers=h_consulta).json() == cliente.get(URL, params=params, headers=h_consulta).json()


def test_serie_mensual_suma_los_dias_del_mes(cliente, h_consulta):
    params = {"desde": "2025-01-01", "hasta": "2025-03-31"}
    mensual = cliente.get(URL, params={**params, "agregacion": "mensual"}, headers=h_consulta).json()
    diaria = cliente.get(URL, params=params, headers=h_consulta).json()
    assert [p["fecha"] for p in mensual["serie"]] == ["2025-01", "2025-02", "2025-03"]
    assert abs(sum(p["valor_mm"] for p in mensual["serie"]) - diaria["resumen"]["total_mm"]) < 0.2
    enero = sum(p["valor_mm"] for p in diaria["serie"] if p["fecha"].startswith("2025-01"))
    assert abs(mensual["serie"][0]["valor_mm"] - enero) < 0.2


def test_serie_mensual_admite_muchos_anios(cliente, h_consulta):
    r = cliente.get(URL, params={"desde": "2000-01-01", "hasta": "2025-12-31", "agregacion": "mensual"}, headers=h_consulta)
    assert r.status_code == 200
    assert len(r.json()["serie"]) == 26 * 12


def test_serie_diaria_demasiado_larga_responde_422(cliente, h_consulta):
    r = cliente.get(URL, params={"desde": "2000-01-01", "hasta": "2025-12-31"}, headers=h_consulta)
    assert r.status_code == 422
    assert "mensual" in r.json()["detail"]


def test_rango_invertido_responde_422(cliente, h_consulta):
    r = cliente.get(URL, params={"desde": "2025-02-01", "hasta": "2025-01-01"}, headers=h_consulta)
    assert r.status_code == 422


def test_sin_fechas_devuelve_el_ultimo_anio(cliente, h_consulta):
    r = cliente.get(URL, headers=h_consulta)
    assert r.status_code == 200
    assert len(r.json()["serie"]) == 365


def test_fecha_con_formato_invalido_responde_422(cliente, h_consulta):
    assert cliente.get(URL, params={"desde": "ayer"}, headers=h_consulta).status_code == 422


def test_estacion_inexistente_responde_404(cliente, h_consulta):
    assert cliente.get("/api/estaciones/00000000/precipitacion", headers=h_consulta).status_code == 404
