import pytest
import requests

import cliente_api


def test_segmentos_envia_n_y_devuelve_json(falsa_api):
    falsa_api.responder(json={"criterio": "c", "segmentos": []})
    assert cliente_api.segmentos(3) == {"criterio": "c", "segmentos": []}
    llamada = falsa_api.llamadas[0]
    assert (llamada["metodo"], llamada["url"], llamada["params"]) == ("GET", "http://api.test/api/v1/segmentos", {"n": 3})


def test_rango_envia_cuerpo(falsa_api):
    falsa_api.responder(json={"estado": "dentro del rango"})
    cliente_api.rango("Sur", 2023, 520)
    llamada = falsa_api.llamadas[0]
    assert (llamada["metodo"], llamada["url"]) == ("POST", "http://api.test/api/v1/rango")
    assert llamada["json"] == {"zona": "Sur", "anio": 2023, "precio_musd": 520}


def test_reventa_envia_cuerpo(falsa_api):
    falsa_api.responder(json={"prob_reventa_3a": 0.1})
    cliente_api.reventa("Sur", "URBANO", 2)
    assert falsa_api.llamadas[0]["json"] == {"zona": "Sur", "tipo_predio": "URBANO", "ventas_previas": 2}


@pytest.mark.parametrize("respuesta, esperado", [
    ({"status": 404, "json": {"detail": "No hay datos históricos para Sur en 2025."}}, "No hay datos históricos para Sur en 2025."),
    ({"status": 422, "json": {"detail": []}}, "Entrada no válida"),
    ({"status": 503, "json": {"detail": "x"}}, "no está disponible"),
    ({"error": requests.ConnectionError()}, "http://api.test/api/v1"),
    ({"error": requests.Timeout()}, "http://api.test/api/v1"),
])
def test_errores_se_traducen(falsa_api, respuesta, esperado):
    falsa_api.responder(**respuesta)
    with pytest.raises(cliente_api.ErrorAPI) as e:
        cliente_api.salud()
    assert esperado in str(e.value)


def test_base_url_usa_variable_de_entorno(monkeypatch):
    monkeypatch.setenv("API_URL", "http://api:8001/api/v1/")
    assert cliente_api.base_url() == "http://api:8001/api/v1"


def test_base_url_por_defecto(monkeypatch):
    monkeypatch.delenv("API_URL", raising=False)
    assert cliente_api.base_url() == "http://localhost:8001/api/v1"


def test_tabla_inexistente_devuelve_none():
    assert cliente_api.tabla("no_existe") is None


def test_anios_disponibles():
    assert cliente_api.anios_disponibles() == [2021, 2022, 2023]
