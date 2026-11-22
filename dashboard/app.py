"""Tablero del Grupo 31 (Dash). Tres pantallas, según mockup/mockup_tablero.html.

Responsable: Jorge. Uso, desde la raíz del repositorio:   python dashboard/app.py   (http://localhost:8050)
Las pantallas están en dashboard/pages/ (una por archivo) y leen las tablas de dashboard/data/ (las genera `python -m src.tablas`).
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # raíz del repositorio, para `from src import ...`

import dash
from dash import Dash, dcc, html

from estado import estado_api

app = Dash(__name__, use_pages=True, pages_folder="pages", title="Grupo 31 · Referencia histórica de valores en Bogotá")
server = app.server  # para gunicorn y Docker más adelante

def layout():
    """Función, no valor fijo: así el estado de la API se consulta en cada carga de página y el tablero se recupera si la API arranca después."""
    return html.Div(
        className="app",
        children=[
            html.Header([html.Span("Referencia histórica de valores de compraventas en Bogotá · Grupo 31"), estado_api()]),
            html.Nav(
                [dcc.Link(p["name"], href=p["relative_path"], className="tab") for p in dash.page_registry.values()]
            ),
            dash.page_container,
            html.Footer("Referencia histórica de valores registrados 2021-2023. No es un avalúo ni una recomendación de compra."),
        ],
    )


app.layout = layout

if __name__ == "__main__":
    app.run(debug=os.environ.get("DASH_DEBUG") == "1", host="0.0.0.0", port=int(os.environ.get("PORT", 8050)))
