"""Indicador del estado de la API para el encabezado del tablero."""
from dash import html

import cliente_api


def estado_api() -> html.Span:
    """Consulta GET /health: 'API conectada · modelo X' o 'API no disponible'. Se llama en cada carga de página."""
    try:
        s = cliente_api.salud()
    except cliente_api.ErrorAPI:
        return html.Span("API no disponible", className="estado estado-caida")
    return html.Span(f"API conectada · modelo {s['model_version']}", className="estado estado-ok")
