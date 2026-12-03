"""POST /api/prediccion/simular"""

COMPLETO = {
    "pendiente_media": 45,
    "melton": 0.8,
    "densidad_drenaje": 1.5,
    "precip_max_diaria_mm": 90,
    "cobertura_boscosa_pct": 40,
}


def simular(cliente, cabecera, cuerpo):
    return cliente.post("/api/prediccion/simular", json=cuerpo, headers=cabecera)


def test_sin_cambios_el_escenario_es_igual_a_la_base(cliente, h_analista):
    r = simular(cliente, h_analista, {"id_unidad": 2, "atributos": {}})
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["escenario"] == cuerpo["base"]
    assert all(v == 0 for v in cuerpo["diferencia_puntos"].values())


def test_mas_bosque_reduce_la_probabilidad_de_clase_alta(cliente, h_analista):
    r = simular(cliente, h_analista, {"id_unidad": 2, "atributos": {"cobertura_boscosa_pct": 100}}).json()
    assert r["escenario"]["probabilidades"]["Alta"] < r["base"]["probabilidades"]["Alta"]
    assert r["diferencia_puntos"]["Alta"] < 0
    assert r["atributos_usados"]["cobertura_boscosa_pct"] == 100


def test_mas_lluvia_aumenta_la_probabilidad_de_clase_alta(cliente, h_analista):
    r = simular(cliente, h_analista, {"id_unidad": 0, "atributos": {"precip_max_diaria_mm": 140}}).json()
    assert r["diferencia_puntos"]["Alta"] > 0


def test_las_probabilidades_suman_uno(cliente, h_analista):
    for pendiente in (0, 30, 60, 100):
        r = simular(cliente, h_analista, {"id_unidad": 1, "atributos": {"pendiente_media": pendiente}}).json()
        assert abs(sum(r["escenario"]["probabilidades"].values()) - 1) < 0.001


def test_unidad_nueva_con_todos_los_atributos(cliente, h_analista):
    r = simular(cliente, h_analista, {"atributos": COMPLETO})
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["id_unidad"] is None and cuerpo["base"] is None and cuerpo["diferencia_puntos"] is None
    assert cuerpo["escenario"]["clase_predicha"] in ("Baja", "Media", "Alta")


def test_unidad_nueva_incompleta_lista_lo_que_falta(cliente, h_analista):
    r = simular(cliente, h_analista, {"atributos": {"melton": 0.8}})
    assert r.status_code == 422
    assert "pendiente_media" in r.json()["detail"]


def test_unidad_inexistente_responde_404(cliente, h_analista):
    assert simular(cliente, h_analista, {"id_unidad": 99, "atributos": {}}).status_code == 404


def test_valor_fuera_de_rango_responde_422(cliente, h_analista):
    r = simular(cliente, h_analista, {"id_unidad": 2, "atributos": {"cobertura_boscosa_pct": 150}})
    assert r.status_code == 422


def test_simular_no_modifica_los_datos_guardados(cliente, h_analista, h_consulta):
    antes = cliente.get("/api/unidades/2", headers=h_consulta).json()
    simular(cliente, h_analista, {"id_unidad": 2, "atributos": {"cobertura_boscosa_pct": 100}})
    assert cliente.get("/api/unidades/2", headers=h_consulta).json() == antes
