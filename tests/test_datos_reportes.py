"""/api/datos/carga y /api/reportes/{tipo}"""
import csv
import io


def subir(cliente, cabecera, tipo, nombre, contenido=b"x,y\n1,2\n"):
    return cliente.post("/api/datos/carga", data={"tipo": tipo}, files={"archivo": (nombre, contenido)}, headers=cabecera)


def test_carga_valida_devuelve_id_y_se_valida_en_dos_consultas(cliente, h_analista):
    r = subir(cliente, h_analista, "lluvia", "precipitacion.csv")
    assert r.status_code == 202
    id_tarea = r.json()["id_tarea"]
    assert r.json()["estado"] == "pendiente"

    primera = cliente.get(f"/api/datos/carga/{id_tarea}", headers=h_analista).json()
    assert primera["estado"] == "validando" and primera["informe"] is None

    segunda = cliente.get(f"/api/datos/carga/{id_tarea}", headers=h_analista).json()
    assert segunda["estado"] == "completada"
    assert segunda["informe"]["errores"] == []
    assert segunda["informe"]["crs_destino"] == "EPSG:9377"
    assert segunda["archivo"] == "precipitacion.csv"


def test_carga_con_extension_incorrecta_termina_con_errores(cliente, h_analista):
    id_tarea = subir(cliente, h_analista, "dem", "dem.csv").json()["id_tarea"]
    cliente.get(f"/api/datos/carga/{id_tarea}", headers=h_analista)
    final = cliente.get(f"/api/datos/carga/{id_tarea}", headers=h_analista).json()
    assert final["estado"] == "con_errores"
    assert final["informe"]["errores"][0]["codigo"] == "FORMATO_NO_VALIDO"


def test_carga_de_archivo_vacio_termina_con_errores(cliente, h_analista):
    id_tarea = subir(cliente, h_analista, "lluvia", "vacio.csv", b"").json()["id_tarea"]
    cliente.get(f"/api/datos/carga/{id_tarea}", headers=h_analista)
    final = cliente.get(f"/api/datos/carga/{id_tarea}", headers=h_analista).json()
    assert final["estado"] == "con_errores"
    assert "ARCHIVO_VACIO" in [e["codigo"] for e in final["informe"]["errores"]]


def test_carga_con_nombre_con_ruta_guarda_solo_el_nombre(cliente, h_analista):
    id_tarea = subir(cliente, h_analista, "eventos", "../../etc/eventos.csv").json()["id_tarea"]
    cliente.get(f"/api/datos/carga/{id_tarea}", headers=h_analista)
    assert cliente.get(f"/api/datos/carga/{id_tarea}", headers=h_analista).json()["archivo"] == "eventos.csv"


def test_carga_con_tipo_desconocido_responde_422(cliente, h_analista):
    assert subir(cliente, h_analista, "fotos", "a.csv").status_code == 422


def test_carga_sin_archivo_responde_422(cliente, h_analista):
    r = cliente.post("/api/datos/carga", data={"tipo": "lluvia"}, headers=h_analista)
    assert r.status_code == 422


def test_estado_de_carga_inexistente_responde_404(cliente, h_analista):
    assert cliente.get("/api/datos/carga/99", headers=h_analista).status_code == 404


def test_reporte_csv(cliente, h_consulta):
    r = cliente.get("/api/reportes/csv", headers=h_consulta)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    filas = list(csv.DictReader(io.StringIO(r.text)))
    assert len(filas) == 9
    assert {"clase_predicha", "prob_alta", "clase_manual", "melton", "tc_kirpich_min"} <= set(filas[0])
    assert filas[2]["nombre"] == "Microcuenca 2 · La Piñuela"


def test_reporte_geojson_coincide_con_la_lista_de_unidades(cliente, h_consulta):
    r = cliente.get("/api/reportes/geojson", headers=h_consulta)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/geo+json")
    assert r.json() == cliente.get("/api/unidades", headers=h_consulta).json()


def test_reporte_pdf_aun_no_esta_implementado(cliente, h_consulta):
    assert cliente.get("/api/reportes/pdf", headers=h_consulta).status_code == 501


def test_reporte_de_tipo_desconocido_responde_422(cliente, h_consulta):
    assert cliente.get("/api/reportes/xlsx", headers=h_consulta).status_code == 422
