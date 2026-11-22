"""Pantalla 3: rango de una oferta. El usuario elige zona y año, escribe el precio y ve el rango esperado (p10, mediana y p90):
el histórico (percentiles registrados) y el que predice el modelo de rango, ambos desde POST /rango de la API."""
import dash
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

import cliente_api
from formato import miles

dash.register_page(__name__, path="/oferta", name="3. Rango de una oferta")
ANIOS = cliente_api.anios_disponibles() or [2021, 2022, 2023]
COLOR_ESTADO = {"por debajo del rango": "#b45309", "dentro del rango": "#15803d", "por encima del rango": "#b91c1c"}


def layout(zona="Norte", anio=None, precio=None, **_):
    """Acepta valores iniciales por URL, por ejemplo /oferta?zona=Sur&anio=2022&precio=400."""
    zona = zona if zona in cliente_api.ZONAS else "Norte"
    anio = int(anio) if anio and str(anio).isdigit() and int(anio) in ANIOS else ANIOS[-1]
    precio = float(precio) if precio else 450
    return html.Div([
        html.H3("¿El precio de la oferta está dentro de lo habitual?"),
        html.P("Compara el precio con los valores registrados en la zona y el año elegidos, en millones de pesos constantes.", className="nota"),
        html.Div([
            html.Div([html.Label("Zona registral"), dcc.Dropdown(cliente_api.ZONAS, zona, id="oferta-zona", clearable=False)]),
            html.Div([html.Label("Año de referencia"), dcc.Dropdown(ANIOS, anio, id="oferta-anio", clearable=False)]),
            html.Div([html.Label("Precio de la oferta (M$ constantes)"), dcc.Input(id="oferta-precio", type="number", value=precio, min=0, debounce=True)]),
        ], className="controles"),
        html.Div(id="oferta-resultado"),
    ])


def mostrar(zona, anio, precio):
    if precio is None:
        return html.P("Escribe un precio para compararlo con el rango histórico.", className="nota")
    if precio <= 0:
        return html.P("El precio de la oferta debe ser mayor que 0.", className="aviso")
    try:
        resp = cliente_api.rango(zona, int(anio), float(precio))
    except cliente_api.ErrorAPI as e:
        return html.P(str(e), className="aviso")
    r = {**resp["historico"], "estado": resp["estado"]}
    m = resp["modelo"] and {**resp["modelo"], "estado": estado(precio, resp["modelo"]["p10"], resp["modelo"]["p90"])}
    fig = go.Figure()
    fig.add_shape(type="line", x0=r["p10"], x1=r["p90"], y0=0, y1=0, line={"color": "#9fb4c7", "width": 6}, layer="below")
    fig.add_shape(type="line", x0=r["p25"], x1=r["p75"], y0=0, y1=0, line={"color": "#2a6f97", "width": 16}, layer="below")
    fig.add_scatter(x=[r["p50"]], y=[0], mode="markers", marker={"symbol": "line-ns", "size": 28, "line": {"width": 3, "color": "black"}}, name="Mediana",
                    hovertemplate="Mediana %{x:,.0f} M$<extra></extra>")
    fig.add_scatter(x=[precio], y=[0], mode="markers", marker={"symbol": "diamond", "size": 20, "color": COLOR_ESTADO[r["estado"]], "line": {"width": 1, "color": "white"}},
                    name="Oferta", hovertemplate="Oferta %{x:,.0f} M$<extra></extra>")
    for x, t in ((r["p10"], "p10"), (r["p50"], "mediana"), (r["p90"], "p90")):   # con el modelo, las etiquetas van arriba
        fig.add_annotation(x=x, y=0, text=f"{t}<br>{x:,.0f}", yshift=-42 if m is None else 34, showarrow=False, font={"size": 11})
    if m is not None:   # rango que predice el modelo (models/rango/v1), en una segunda fila
        fig.add_shape(type="line", x0=m["p10"], x1=m["p90"], y0=-0.6, y1=-0.6, line={"color": "#e07a5f", "width": 6, "dash": "dot"}, layer="below")
        fig.add_scatter(x=[m["p10"], m["p50"], m["p90"]], y=[-0.6] * 3, mode="markers", marker={"symbol": "line-ns", "size": 18, "line": {"width": 3, "color": "#e07a5f"}},
                        name="Modelo", customdata=["p10", "mediana", "p90"], hovertemplate="Modelo, %{customdata}: %{x:,.0f} M$<extra></extra>")
        fig.add_scatter(x=[precio], y=[-0.6], mode="markers", marker={"symbol": "diamond", "size": 14, "color": COLOR_ESTADO[m["estado"]], "line": {"width": 1, "color": "white"}},
                        hoverinfo="skip")
        for x, t in ((m["p10"], "p10"), (m["p50"], "mediana"), (m["p90"], "p90")):
            fig.add_annotation(x=x, y=-0.6, text=f"{x:,.0f}", yshift=-20, showarrow=False, font={"size": 11, "color": "#b4532f"})
        fig.add_annotation(x=0, y=0, text="Histórico", xanchor="left", showarrow=False, font={"size": 12, "color": "#2a6f97"})
        fig.add_annotation(x=0, y=-0.6, text="Modelo", xanchor="left", showarrow=False, font={"size": 12, "color": "#e07a5f"})
    fig.update_layout(height=190 if m is None else 270, margin={"l": 20, "r": 20, "t": 10, "b": 40}, showlegend=False, plot_bgcolor="white",
                      xaxis={"title": f"Millones de pesos de {r['mes_ref']}", "range": [0, max(r["p90"], precio) * 1.1], "gridcolor": "#e7ebf0"},
                      yaxis={"visible": False, "range": [-1, 1] if m is None else [-1.2, 1.0]})
    n_txt = miles(r["n"])
    return html.Div([
        html.Div(f"La oferta de {precio:,.0f} M$ está {r['estado']}.", className="veredicto", style={"borderColor": COLOR_ESTADO[r["estado"]], "color": COLOR_ESTADO[r["estado"]]}),
        dcc.Graph(figure=fig, config={"displayModeBar": False}),
        html.P(f"Rango esperado en {zona}, {anio}: p10 {r['p10']:,.0f} · mediana {r['p50']:,.0f} · p90 {r['p90']:,.0f} M$ "
               f"(barra gruesa: p25 a p75). Se basa en {n_txt} compraventas con valor registradas ese año.", className="nota"),
        texto_modelo(zona, anio, precio, m),
        html.P("Referencia histórica de valores registrados, no un avalúo. Un precio fuera del rango no implica fraude ni mala oferta.", className="nota"),
    ])


def estado(precio, p10, p90) -> str:
    return "por debajo del rango" if precio < p10 else ("por encima del rango" if precio > p90 else "dentro del rango")


def texto_modelo(zona, anio, precio, m):
    """Resumen del rango que predice el modelo; aviso si todavía no se ha entrenado."""
    if m is None:
        return html.P("El rango del modelo no está disponible en este momento.", className="aviso")
    return html.P(f"Rango que predice el modelo (gradient boosting por cuantiles, línea punteada) para {zona} a mitad de {anio}: "
                  f"p10 {m['p10']:,.0f} · mediana {m['p50']:,.0f} · p90 {m['p90']:,.0f} M$; con él la oferta está {m['estado']}. "
                  "En la validación con 2023 el modelo no superó a los percentiles históricos, por eso el veredicto principal usa el histórico.",
                  className="nota")


callback(Output("oferta-resultado", "children"), Input("oferta-zona", "value"), Input("oferta-anio", "value"), Input("oferta-precio", "value"))(mostrar)
