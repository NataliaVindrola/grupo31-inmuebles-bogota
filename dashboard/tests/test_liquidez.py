import cliente_api
from pages import liquidez
from tests.conftest import como_texto

RESPUESTA = {"zona": "Sur", "tipo_predio": "URBANO", "ventas_previas": 2, "prob_reventa_3a": 0.1062, "prob_zona_3a": 0.0778}


def test_estimar_muestra_probabilidad(falsa_api):
    falsa_api.responder(json=RESPUESTA)
    texto = como_texto(liquidez.estimar("Sur", "URBANO", 2))
    assert "10,6 %" in texto and "7,8 %" in texto


def test_estimar_previas_vacio_envia_cero(falsa_api):
    falsa_api.responder(json=RESPUESTA)
    liquidez.estimar("Sur", "URBANO", None)
    assert falsa_api.llamadas[0]["json"]["ventas_previas"] == 0


def test_estimar_previas_fuera_de_rango(falsa_api):
    resultado = como_texto(liquidez.estimar("Sur", "URBANO", 99))
    assert "entre 0 y 50" in resultado and '"className": "aviso"' in resultado
    assert falsa_api.llamadas == []


def test_estimar_api_caida(falsa_api):
    falsa_api.responder(error=cliente_api.requests.Timeout())
    assert '"className": "aviso"' in como_texto(liquidez.estimar("Sur", "URBANO", 1))
    assert len(falsa_api.llamadas) == 1
