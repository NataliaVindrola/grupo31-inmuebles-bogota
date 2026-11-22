"""Pantalla 2: liquidez, probabilidad de reventa por zona (Kaplan-Meier, desde dashboard/data/) y valores a 1, 3 y 5 años, y la
probabilidad de reventa a 3 años que estima el modelo de reventa de un predio (POST /reventa de la API)."""
import dash
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

import cliente_api
from formato import miles, pct

dash.register_page(__name__, path="/liquidez", name="2. Liquidez")
COLORES = {"Norte": "#2a6f97", "Centro": "#e07a5f", "Sur": "#3d9970"}


def layout(**_):
    df, res = cliente_api.tabla("liquidez"), cliente_api.tabla("liquidez_resumen")
    if df is None or res is None:
        return html.Div("Falta dashboard/data/liquidez.csv (ejecutar python -m src.tablas).", className="aviso")
    fig = go.Figure()
    for zona in cliente_api.ZONAS:
        d = df[df["zona"] == zona]
        fig.add_scatter(x=d["anios"], y=d["prob_reventa"], mode="lines", name=f"{zona} (n={miles(d['n'].iloc[0])})",
                        line={"color": COLORES[zona], "width": 3, "shape": "hv"}, hovertemplate="%{x:.1f} años: %{y:.1%}<extra>" + zona + "</extra>")
    fig.update_layout(height=340, margin={"l": 60, "r": 20, "t": 20, "b": 50}, paper_bgcolor="white", plot_bgcolor="white",
                      xaxis={"title": "Años desde la compra", "gridcolor": "#e7ebf0"}, yaxis={"title": "Probabilidad acumulada de reventa", "tickformat": ".0%", "gridcolor": "#e7ebf0"},
                      legend={"orientation": "h", "y": 1.12})
    filas = [html.Tr([html.Th(c) for c in ("Zona", "A 1 año", "A 3 años", "A 5 años", "Compraventas")])]
    for zona in cliente_api.ZONAS:
        r = res[res["zona"] == zona].iloc[0]
        filas.append(html.Tr([html.Td(zona), html.Td(pct(r["prob_1a"])), html.Td(pct(r["prob_3a"])), html.Td(pct(r["prob_5a"])), html.Td(miles(r["n"]))]))
    return html.Div([
        html.H3("¿Podré vender sin esperar años? Probabilidad de reventa por zona"),
        html.P("Curvas de Kaplan-Meier con las compraventas de 2015 a 2023; los predios que aún no se revenden se tratan como censurados.", className="nota"),
        dcc.Graph(figure=fig, config={"displayModeBar": False}),
        html.Table(filas, className="tabla"),
        html.P("Las diferencias entre zonas son de uno o dos puntos y el orden entre Norte y Sur cambia según la cohorte de compra: "
               "se presenta como orden de magnitud, no como un ranking fino.", className="nota"),
        html.H4("Probabilidad de reventa a 3 años de un predio (modelo)"),
        html.Div([
            html.Div([html.Label("Zona registral"), dcc.Dropdown(cliente_api.ZONAS, "Norte", id="liq-zona", clearable=False)]),
            html.Div([html.Label("Tipo de predio"), dcc.Dropdown(cliente_api.TIPOS_PREDIO, "URBANO", id="liq-tipo", clearable=False)]),
            html.Div([html.Label("Ventas previas del predio desde 2015"), dcc.Input(id="liq-previas", type="number", value=0, min=0, max=50, step=1, debounce=True)]),
        ], className="controles"),
        html.Div(id="liq-resultado"),
    ])


def estimar(zona, tipo, previas):
    """Probabilidad de reventa a 3 años de un predio según el modelo, junto a la de su zona. Ventas previas vacías cuentan como 0."""
    previas = 0 if previas is None else previas
    if not 0 <= previas <= 50:
        return html.P("Las ventas previas deben estar entre 0 y 50.", className="aviso")
    try:
        r = cliente_api.reventa(zona, tipo, int(previas))
    except cliente_api.ErrorAPI as e:
        return html.P(str(e), className="aviso")
    zona_3a = r.get("prob_zona_3a")
    ref = f" La curva de la zona da {pct(zona_3a)} a 3 años." if zona_3a is not None else ""
    return html.Div([
        html.Div([html.Span("Probabilidad estimada de reventa en 3 años", className="kpi-t"), html.Span(pct(r["prob_reventa_3a"]), className="kpi-v")], className="kpi"),
        html.P(f"Modelo de gradient boosting con zona, tipo de predio, mes de compra y ventas previas.{ref} "
               "En la validación temporal (compras 2018-2020) su AUC apenas supera a la tasa por zona: es una referencia, no un pronóstico del predio.",
               className="nota"),
    ])


callback(Output("liq-resultado", "children"), Input("liq-zona", "value"), Input("liq-tipo", "value"), Input("liq-previas", "value"))(estimar)
