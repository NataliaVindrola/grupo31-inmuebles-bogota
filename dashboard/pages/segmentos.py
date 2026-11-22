"""Pantalla 1: dónde concentrar la búsqueda. Junta el ranking de 3 a 5 segmentos (GET /segmentos de la API: retorno real, intervalo del
90 %, n y probabilidad de reventa a 3 años) con el mapa de calor zona x rango de valor (dashboard/data/segmentos.csv), donde las
celdas del ranking llevan su posición."""
import dash
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

import cliente_api

dash.register_page(__name__, path="/", name="1. Segmentos")


def pct(v: float, signo: bool = False) -> str:
    """0.1774 -> '17,7 %' (con signo: '+17,7 %'), con coma decimal."""
    return f"{v:+.1%}".replace(".", ",").replace("%", " %") if signo else f"{v:.1%}".replace(".", ",").replace("%", " %")


def filas_ranking(segmentos: list[dict]) -> list[dict]:
    """Textos ya formateados de cada segmento del ranking, para la tabla."""
    return [{
        "posicion": s["posicion"],
        "segmento": f"{s['zona']} · Q{s['q']} ({s['rango_min_musd']:.0f}–{s['rango_max_musd']:.0f} M$)",
        "retorno": pct(s["retorno_real_anual"], signo=True),
        "intervalo": f"{pct(s['ic_inf'])} a {pct(s['ic_sup'])}",
        "n": f"{s['n']:,}".replace(",", "."),
        "reventa_3a": pct(s["prob_reventa_3a_zona"]),
    } for s in segmentos]


def figura_mapa(df, ranking: list[dict]) -> go.Figure:
    """Mapa de calor zona x rango con el retorno real; las celdas del ranking llevan '#posición' y un borde."""
    z = df.pivot(index="zona", columns="q", values="mediana_real").reindex(cliente_api.ZONAS)
    n = df.pivot(index="zona", columns="q", values="n").reindex(cliente_api.ZONAS)
    ic = (df.assign(t=lambda d: d["ic_inf"].map(pct) + " a " + d["ic_sup"].map(pct))
            .pivot(index="zona", columns="q", values="t").reindex(cliente_api.ZONAS))
    rango = df.drop_duplicates("q").set_index("q")
    etiquetas = [f"Q{q}<br>{rango.loc[q, 'rango_min_musd']:.0f}–{rango.loc[q, 'rango_max_musd']:.0f} M$" for q in z.columns]
    puesto = {(s["zona"], s["q"]): s["posicion"] for s in ranking}
    zonas, qs = list(z.index), list(z.columns)
    texto = [[(f"#{puesto[(zonas[i], qs[j])]} " if (zonas[i], qs[j]) in puesto else "") + f"{pct(z.iloc[i, j], signo=True)}<br>n={int(n.iloc[i, j])}"
              + ("" if n.iloc[i, j] >= 100 else "*") for j in range(z.shape[1])] for i in range(z.shape[0])]
    hover = [[f"{zonas[i]} · Q{qs[j]}<br>Mediana {pct(z.iloc[i, j], signo=True)}<br>Intervalo 90 %: {ic.iloc[i, j]}<br>n = {int(n.iloc[i, j])}"
              for j in range(z.shape[1])] for i in range(z.shape[0])]
    lim = float(abs(z.values).max())
    fig = go.Figure(go.Heatmap(z=z.values, x=etiquetas, y=zonas, text=texto, texttemplate="%{text}", hovertext=hover, hoverinfo="text",
                               colorscale="RdYlGn", zmid=0, zmin=-lim, zmax=lim, colorbar={"tickformat": ".0%", "title": "Retorno real"}))
    for (zona, q) in puesto:   # el eje es categórico: la celda (i, j) ocupa de i-0.5 a i+0.5
        i, j = zonas.index(zona), qs.index(q)
        fig.add_shape(type="rect", x0=j - 0.5, x1=j + 0.5, y0=i - 0.5, y1=i + 0.5, line={"color": "#1e3a5f", "width": 3})
    fig.update_layout(height=340, margin={"l": 60, "r": 20, "t": 20, "b": 60}, yaxis={"autorange": "reversed"}, paper_bgcolor="white")
    return fig


def bloque_ranking(segmentos: list[dict], criterio: str, error: str | None) -> html.Div:
    if error:
        return html.Div(error, className="aviso")
    filas = filas_ranking(segmentos)
    if not filas:
        return html.Div("Ningún segmento cumple hoy el criterio del ranking (al menos 100 pares y retorno real positivo con confianza).", className="aviso")
    cabecera = html.Tr([html.Th(c) for c in ("#", "Segmento (zona · rango de valor)", "Retorno real anual", "Intervalo 90 %", "Pares (n)", "Reventa a 3 años (zona)")])
    cuerpo = [html.Tr([html.Td(f["posicion"]), html.Td(f["segmento"]), html.Td(f["retorno"]), html.Td(f["intervalo"]), html.Td(f["n"]), html.Td(f["reventa_3a"])])
              for f in filas]
    return html.Div([html.Table([cabecera, *cuerpo], className="tabla ranking"), html.P(criterio, className="nota")])


def actualizar(n: int):
    """Ranking de n segmentos y mapa con sus celdas marcadas. Si la API falla, el ranking es un aviso y el mapa queda sin marcas."""
    try:
        resp = cliente_api.segmentos(int(n))
        segmentos, criterio, error = resp["segmentos"], resp["criterio"], None
    except cliente_api.ErrorAPI as e:
        segmentos, criterio, error = [], "", str(e)
    df = cliente_api.tabla("segmentos")
    return bloque_ranking(segmentos, criterio, error), (figura_mapa(df, segmentos) if df is not None else go.Figure())


def layout(**_):
    df = cliente_api.tabla("segmentos")
    if df is None:
        return html.Div("Falta dashboard/data/segmentos.csv (ejecutar python -m src.tablas).", className="aviso")
    ranking, fig = actualizar(5)
    suf = df[df["suficiente"]]
    mejor, peor = suf.loc[suf["mediana_real"].idxmax()], suf.loc[suf["mediana_real"].idxmin()]
    kpi = lambda t, v: html.Div([html.Span(t, className="kpi-t"), html.Span(v, className="kpi-v")], className="kpi")
    return html.Div([
        html.H3("¿Dónde concentrar la búsqueda?"),
        html.P("Ranking de los segmentos (zona registral y rango de valor de la primera venta) con mayor retorno real anual, es decir, "
               "descontando la inflación, y la probabilidad de reventa a 3 años de su zona. Abajo, el mapa completo; las celdas del ranking "
               "llevan su posición.", className="nota"),
        html.Div([html.Label("Cantidad de segmentos"),
                  dcc.Slider(id="seg-n", min=3, max=5, step=1, value=5, marks={3: "3", 4: "4", 5: "5"})], className="controles"),
        html.Div(ranking, id="seg-ranking"),
        html.H4("Todos los segmentos"),
        dcc.Graph(figure=fig, id="seg-mapa", config={"displayModeBar": False}),
        html.Div([
            kpi("Mayor valorización (n ≥ 100)", f"{mejor['zona']} Q{int(mejor['q'])}: {pct(mejor['mediana_real'], signo=True)}"),
            kpi("Menor valorización (n ≥ 100)", f"{peor['zona']} Q{int(peor['q'])}: {pct(peor['mediana_real'], signo=True)}"),
            kpi("Pares de ventas repetidas", f"{int(df['n'].sum()):,}".replace(",", ".")),
        ], className="kpis"),
        html.P("* Menos de 100 pares: no concluyente. La valorización cubre solo 2022 y 2023, porque el valor existe en el registro desde 2021. "
               "Referencia histórica, no un avalúo ni una recomendación de compra.", className="nota"),
    ])


callback(Output("seg-ranking", "children"), Output("seg-mapa", "figure"), Input("seg-n", "value"))(actualizar)
