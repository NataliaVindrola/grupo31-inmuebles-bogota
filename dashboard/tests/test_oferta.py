import cliente_api
from pages import oferta
from tests.conftest import como_texto

HISTORICO = {"p10": 81.6, "p25": 111.2, "p50": 170.7, "p75": 230.0, "p90": 339.5, "n": 21360, "mes_ref": "2026-09"}
RESPUESTA = {"zona": "Sur", "anio": 2023, "precio_musd": 520, "estado": "por encima del rango", "historico": HISTORICO,
             "modelo": {"p10": 78.8, "p50": 168.2, "p90": 345.7}}


def test_mostrar_veredicto(falsa_api):
    falsa_api.responder(json=RESPUESTA)
    texto = como_texto(oferta.mostrar("Sur", 2023, 520))
    assert "por encima del rango" in texto and "21.360" in texto
    assert len(falsa_api.llamadas) == 1 and falsa_api.llamadas[0]["json"] == {"zona": "Sur", "anio": 2023, "precio_musd": 520.0}


def test_mostrar_sin_modelo(falsa_api):
    falsa_api.responder(json={**RESPUESTA, "modelo": None})
    texto = como_texto(oferta.mostrar("Sur", 2023, 520))
    assert "El rango del modelo no está disponible" in texto and "por encima del rango" in texto


def test_mostrar_precio_invalido(falsa_api):
    assert "Escribe un precio" in como_texto(oferta.mostrar("Sur", 2023, None))
    for precio in (0, -5):
        assert "mayor que 0" in como_texto(oferta.mostrar("Sur", 2023, precio))
    assert falsa_api.llamadas == []


def test_mostrar_sin_historico(falsa_api):
    falsa_api.responder(status=404, json={"detail": "No hay datos históricos para Sur en 2023."})
    texto = como_texto(oferta.mostrar("Sur", 2023, 520))
    assert '"className": "aviso"' in texto and "No hay datos históricos para Sur en 2023." in texto
