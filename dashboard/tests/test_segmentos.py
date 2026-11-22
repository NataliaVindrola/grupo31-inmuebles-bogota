import cliente_api
from tests.conftest import como_texto
from pages import segmentos

NORTE_Q2 = {"posicion": 1, "zona": "Norte", "q": 2, "rango_min_musd": 90.0, "rango_max_musd": 129.2, "n": 206,
            "retorno_real_anual": 0.1774, "ic_inf": 0.1151, "ic_sup": 0.1991, "prob_reventa_3a_zona": 0.0778}
SUR_Q1 = {**NORTE_Q2, "posicion": 2, "zona": "Sur", "q": 1, "rango_min_musd": 5.0, "rango_max_musd": 60.0, "n": 731,
          "retorno_real_anual": 0.1481, "ic_inf": 0.1122, "ic_sup": 0.1853, "prob_reventa_3a_zona": 0.0772}


def test_filas_ranking_formatea():
    fila = segmentos.filas_ranking([NORTE_Q2])[0]
    assert fila["retorno"] == "+17,7 %"
    assert fila["intervalo"] == "11,5 % a 19,9 %"
    assert fila["reventa_3a"] == "7,8 %"
    assert "Norte" in fila["segmento"] and "Q2" in fila["segmento"]


def test_figura_mapa_marca_ranking():
    fig = segmentos.figura_mapa(cliente_api.tabla("segmentos"), [NORTE_Q2, SUR_Q1])
    texto = fig.data[0].text  # filas: Norte, Centro, Sur; columnas: Q1 a Q5
    assert "#1" in texto[0][1]
    assert "#2" in texto[2][0]
    assert "#" not in texto[1][0]
    assert len(fig.layout.shapes) == 2


def test_layout_con_api_caida(falsa_api):
    falsa_api.responder(error=cliente_api.requests.ConnectionError())
    pantalla = como_texto(segmentos.layout())
    assert '"className": "aviso"' in pantalla
    assert "Heatmap" in pantalla or "heatmap" in pantalla


def test_ranking_vacio_o_corto(falsa_api):
    assert segmentos.filas_ranking([]) == []
    falsa_api.responder(json={"criterio": "c", "segmentos": [NORTE_Q2, SUR_Q1]})
    ranking, _ = segmentos.actualizar(5)
    assert como_texto(ranking).count("Norte ·") == 1 and como_texto(ranking).count("Sur ·") == 1
    falsa_api.responder(json={"criterio": "c", "segmentos": []})
    ranking, _ = segmentos.actualizar(5)
    assert "Ningún segmento" in como_texto(ranking) and "<table" not in como_texto(ranking).lower() and '"Table"' not in como_texto(ranking)
