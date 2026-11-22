import cliente_api
import estado
from tests.conftest import como_texto


def test_estado_api_disponible(falsa_api):
    falsa_api.responder(json={"name": "API Inmuebles Bogotá - Grupo 31", "api_version": "0.1.0", "model_version": "1.0.0"})
    texto = como_texto(estado.estado_api())
    assert "modelo 1.0.0" in texto and "estado-ok" in texto


def test_estado_api_caida(falsa_api):
    falsa_api.responder(error=cliente_api.requests.ConnectionError())
    texto = como_texto(estado.estado_api())
    assert "API no disponible" in texto and "estado-caida" in texto
