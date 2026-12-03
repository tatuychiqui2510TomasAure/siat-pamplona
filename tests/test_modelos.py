"""/api/modelos, /api/clusters."""


def test_lista_de_modelos_con_xgboost_activo(cliente, h_analista):
    modelos = cliente.get("/api/modelos", headers=h_analista).json()
    assert [m["algoritmo"] for m in modelos] == ["regresion_logistica", "random_forest", "xgboost"]
    assert [m["activo"] for m in modelos] == [False, False, True]
    xgb = modelos[2]
    assert xgb["f1_macro"] == 0.71 and xgb["auc"] == 0.85
    assert set(xgb["f1_por_clase"]) == {"Baja", "Media", "Alta"}
    assert len(xgb["matriz_confusion"]) == 3 and all(len(f) == 3 for f in xgb["matriz_confusion"])


def test_entrenar_crea_modelos_nuevos_sin_activarlos(cliente, h_analista):
    r = cliente.post("/api/modelos/entrenar", json={"algoritmos": ["random_forest", "xgboost"]}, headers=h_analista)
    assert r.status_code == 202
    assert r.json()["modelos"] == [4, 5]
    modelos = cliente.get("/api/modelos", headers=h_analista).json()
    assert len(modelos) == 5
    assert [m["version"] for m in modelos[3:]] == ["v1.3", "v1.4"]
    assert [m["activo"] for m in modelos].count(True) == 1
    assert modelos[3]["hiperparametros"]["semilla"] == 42


def test_entrenar_respeta_semilla_y_balanceo(cliente, h_analista):
    cliente.post("/api/modelos/entrenar",
                 json={"algoritmos": ["xgboost"], "semilla": 7, "balanceo": "smote", "n_particiones": 3},
                 headers=h_analista)
    nuevo = cliente.get("/api/modelos", headers=h_analista).json()[-1]
    assert nuevo["hiperparametros"]["semilla"] == 7
    assert nuevo["hiperparametros"]["balanceo"] == "smote"
    assert nuevo["hiperparametros"]["n_particiones"] == 3


def test_entrenar_sin_algoritmos_responde_422(cliente, h_analista):
    assert cliente.post("/api/modelos/entrenar", json={"algoritmos": []}, headers=h_analista).status_code == 422


def test_entrenar_con_algoritmo_desconocido_responde_422(cliente, h_analista):
    r = cliente.post("/api/modelos/entrenar", json={"algoritmos": ["red_neuronal"]}, headers=h_analista)
    assert r.status_code == 422


def test_activar_cambia_el_modelo_activo_y_la_version_en_el_mapa(cliente, h_analista, h_consulta):
    r = cliente.put("/api/modelos/2/activar", headers=h_analista)
    assert r.status_code == 200
    assert r.json()["modelo"]["id"] == 2
    assert r.json()["predicciones_recalculadas"] == 9
    activos = [m["id"] for m in cliente.get("/api/modelos", headers=h_analista).json() if m["activo"]]
    assert activos == [2]
    meta = cliente.get("/api/unidades", headers=h_consulta).json()["meta"]
    assert meta["modelo_version"] == "v1.1"


def test_activar_modelo_inexistente_responde_404(cliente, h_analista):
    assert cliente.put("/api/modelos/99/activar", headers=h_analista).status_code == 404


def test_importancia_compara_pesos_manuales_con_shap(cliente, h_analista):
    filas = cliente.get("/api/modelos/3/importancia", headers=h_analista).json()
    assert len(filas) == 9
    assert abs(sum(f["peso_manual"] for f in filas) - 1) < 1e-9
    shap = [f["shap_medio_normalizado"] for f in filas]
    assert shap == sorted(shap, reverse=True)


def test_importancia_de_modelo_inexistente_responde_404(cliente, h_analista):
    assert cliente.get("/api/modelos/99/importancia", headers=h_analista).status_code == 404


def test_clusters(cliente, h_analista):
    r = cliente.get("/api/clusters", headers=h_analista).json()
    assert r["k"] == 3 and len(r["grupos"]) == 3
    assert sum(g["n_unidades"] for g in r["grupos"]) == 9
    assert len(r["unidades"]) == 9
    assert [u["id_unidad"] for u in r["unidades"] if u["es_anomalia"]] == [5]
