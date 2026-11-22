"""Formato de cifras para las pantallas: coma decimal y punto de miles."""


def pct(v: float, signo: bool = False) -> str:
    """0.1774 -> '17,7 %' (con signo: '+17,7 %')."""
    return (f"{v:+.1%}" if signo else f"{v:.1%}").replace(".", ",").replace("%", " %")


def miles(n: float) -> str:
    """206 -> '206'; 21360 -> '21.360'."""
    return f"{int(n):,}".replace(",", ".")
