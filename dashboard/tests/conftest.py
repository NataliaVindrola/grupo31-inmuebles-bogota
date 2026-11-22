"""Fixtures del tablero: las pantallas hacen `import cliente_api`, así que dashboard/ va al sys.path."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dash import Dash  # noqa: E402

# dash.register_page exige una app creada antes de importar las pantallas; sin carpeta de páginas para que no las cargue sola.
Dash(__name__, use_pages=True, pages_folder="")


class FalsaRespuesta:
    def __init__(self, status_code, cuerpo):
        self.status_code = status_code
        self._cuerpo = cuerpo

    def json(self):
        return self._cuerpo


class FalsaAPI:
    """Reemplaza requests.get y requests.post; registra las llamadas y devuelve lo programado con `responder`."""

    def __init__(self):
        self.llamadas = []
        self._status, self._cuerpo, self._error = 200, {}, None

    def responder(self, status=200, json=None, error=None):
        self._status, self._cuerpo, self._error = status, json if json is not None else {}, error
        return self

    def _atender(self, metodo, url, **kwargs):
        self.llamadas.append({"metodo": metodo, "url": url, **kwargs})
        if self._error is not None:
            raise self._error
        return FalsaRespuesta(self._status, self._cuerpo)


@pytest.fixture
def falsa_api(monkeypatch):
    import requests
    api = FalsaAPI()
    monkeypatch.setattr(requests, "get", lambda url, **kw: api._atender("GET", url, **kw))
    monkeypatch.setattr(requests, "post", lambda url, **kw: api._atender("POST", url, **kw))
    monkeypatch.setenv("API_URL", "http://api.test/api/v1")
    return api


def como_texto(componente) -> str:
    """Serializa un componente de Dash (o una lista) a texto, para buscar contenido y clases en las pruebas."""
    import json

    from plotly.utils import PlotlyJSONEncoder
    return json.dumps(componente, cls=PlotlyJSONEncoder, ensure_ascii=False)
