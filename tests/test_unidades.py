"""GET /api/unidades, /api/unidades/{id} y /api/eventos."""


def test_unidades_devuelve_geojson_con_las_9_microcuencas(cliente, h_consulta):
    r = cliente.get("/api/unidades", headers=h_consulta)
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["type"] == "FeatureCollection"
    assert len(cuerpo["features"]) == 9
    assert cuerpo["meta"]["total_unidades"] == 9
    assert cuerpo["meta"]["geometria_esquematica"] is True


def test_cada_feature_trae_geometria_cerrada_y_propiedades_completas(cliente, h_consulta):
    for f in cliente.get("/api/unidades", headers=h_consulta).json()["features"]:
        anillo = f["geometry"]["coordinates"][0]
        assert f["geometry"]["type"] == "Polygon"
        assert anillo[0] == anillo[-1], "el anillo del polígono debe cerrarse"
        for lon, lat in anillo:  # EPSG:4326 cerca de Pamplona (Leaflet espera lon, lat)
            assert -73 < lon < -72 and 7 < lat < 8
        p = f["properties"]
        assert set(p["probabilidades"]) == {"Baja", "Media", "Alta"}
        assert abs(sum(p["probabilidades"].values()) - 1) < 0.011
        assert p["prob_alta"] == p["probabilidades"]["Alta"]
        # la clase predicha es la de mayor probabilidad
        assert p["clase_predicha"] == max(p["probabilidades"], key=p["probabilidades"].get)


def test_meta_cuenta_las_unidades_en_clase_alta(cliente, h_consulta):
    meta = cliente.get("/api/unidades", headers=h_consulta).json()["meta"]
    assert meta["unidades_alta"] == 2  # La Piñuela (2) y la 7
    assert meta["modelo_version"] == "v1.2"
    assert meta["f1_macro"] == 0.71


def test_filtro_por_clase(cliente, h_consulta):
    r = cliente.get("/api/unidades", params={"clase": "Alta"}, headers=h_consulta).json()
    assert {f["id"] for f in r["features"]} == {2, 7}
    assert r["meta"]["total_unidades"] == 2


def test_filtro_por_cuenca(cliente, h_consulta):
    assert len(cliente.get("/api/unidades", params={"cuenca": "monteadentro"}, headers=h_consulta).json()["features"]) == 9
    assert cliente.get("/api/unidades", params={"cuenca": "Navarro"}, headers=h_consulta).json()["features"] == []


def test_filtro_con_clase_invalida_responde_422(cliente, h_consulta):
    assert cliente.get("/api/unidades", params={"clase": "Peligrosa"}, headers=h_consulta).status_code == 422


def test_ficha_de_la_pinuela(cliente, h_consulta):
    r = cliente.get("/api/unidades/2", headers=h_consulta)
    assert r.status_code == 200
    ficha = r.json()
    assert ficha["nombre"] == "Microcuenca 2 · La Piñuela"
    assert ficha["prediccion"]["clase_predicha"] == "Alta"
    assert ficha["metodo_manual"] == {"indice": 2.4, "clase": "Media"}
    assert ficha["atributos"]["area_km2"] == 1.5098  # valor real del Excel
    assert len(ficha["eventos"]) == 3
    assert {e["tipo"] for e in ficha["eventos"]} == {"creciente", "remocion", "avenida"}


def test_shap_viene_ordenado_por_aporte_absoluto(cliente, h_consulta):
    for id_unidad in range(9):
        shap = cliente.get(f"/api/unidades/{id_unidad}", headers=h_consulta).json()["shap"]
        assert shap["clase_explicada"] == "Alta"
        aportes = [abs(c["shap"]) for c in shap["contribuciones"]]
        assert aportes == sorted(aportes, reverse=True)
        assert len(aportes) == 8


def test_ficha_inexistente_responde_404(cliente, h_consulta):
    r = cliente.get("/api/unidades/99", headers=h_consulta)
    assert r.status_code == 404
    assert "no existe" in r.json()["detail"]


def test_ficha_con_id_no_numerico_responde_422(cliente, h_consulta):
    assert cliente.get("/api/unidades/abc", headers=h_consulta).status_code == 422


def test_unidades_sin_eventos_traen_lista_vacia(cliente, h_consulta):
    assert cliente.get("/api/unidades/0", headers=h_consulta).json()["eventos"] == []


def test_clase_manual_sigue_los_rangos_del_excel():
    from app.backend.servicios import clase_manual

    assert clase_manual(1.75) == "Baja"
    assert clase_manual(1.76) == "Media"
    assert clase_manual(3.74) == "Media"
    assert clase_manual(3.75) == "Alta"


def test_eventos_geojson(cliente, h_consulta):
    r = cliente.get("/api/eventos", headers=h_consulta).json()
    assert len(r["features"]) == 3
    assert all(f["geometry"]["type"] == "Point" for f in r["features"])
