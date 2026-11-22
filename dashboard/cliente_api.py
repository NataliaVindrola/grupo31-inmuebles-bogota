"""Cliente de la API de inmuebles y lectura de las tablas del tablero.

Es el único módulo del tablero que habla HTTP con la API (ranking de segmentos, rango de una oferta y probabilidad de reventa) y que
lee los CSV de dashboard/data/ (mapa de calor y curvas de liquidez, que la API no expone). La URL base sale de la variable de entorno
API_URL: en docker compose es http://api:8001/api/v1. dashboard/servicios.py no se usa aquí porque lo importa la API.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import requests

DATOS = Path(__file__).parent / "data"
ZONAS = ["Norte", "Centro", "Sur"]
TIPOS_PREDIO = ["URBANO", "RURAL", "SIN INFORMACION"]
TIEMPO_ESPERA = 5  # segundos


class ErrorAPI(Exception):
    """La API no respondió o rechazó la consulta; str(e) es un mensaje que se puede mostrar al usuario."""


def base_url() -> str:
    """Dirección base de la API, leída en cada llamada para que un cambio de entorno se note sin reiniciar."""
    return os.environ.get("API_URL", "http://localhost:8001/api/v1").rstrip("/")


def _detalle(respuesta) -> str:
    try:
        d = respuesta.json().get("detail")
    except Exception:
        return ""
    return d if isinstance(d, str) else ""


def _llamar(metodo: str, ruta: str, **kwargs) -> dict:
    url = f"{base_url()}{ruta}"
    try:
        r = (requests.get if metodo == "GET" else requests.post)(url, timeout=TIEMPO_ESPERA, **kwargs)
    except (requests.ConnectionError, requests.Timeout) as e:
        raise ErrorAPI(f"No se pudo conectar con la API en {base_url()}.") from e
    if r.status_code == 404:
        raise ErrorAPI(_detalle(r) or "No hay datos para esa consulta.")
    if r.status_code == 422:
        raise ErrorAPI("Entrada no válida: revisa la zona, el año y el valor.")
    if r.status_code == 503:
        raise ErrorAPI(f"El servicio de la API no está disponible en este momento. {_detalle(r)}".strip())
    if r.status_code != 200:
        raise ErrorAPI(f"La API respondió con el código {r.status_code}.")
    return r.json()


def salud() -> dict:
    return _llamar("GET", "/health")


def segmentos(n: int = 5) -> dict:
    return _llamar("GET", "/segmentos", params={"n": n})


def rango(zona: str, anio: int, precio_musd: float) -> dict:
    return _llamar("POST", "/rango", json={"zona": zona, "anio": anio, "precio_musd": precio_musd})


def reventa(zona: str, tipo_predio: str, ventas_previas: int) -> dict:
    return _llamar("POST", "/reventa", json={"zona": zona, "tipo_predio": tipo_predio, "ventas_previas": ventas_previas})


def tabla(nombre: str) -> pd.DataFrame | None:
    """Lee dashboard/data/<nombre>.csv; None si no existe (las pantallas lo avisan). Las columnas de porcentaje son fracciones (0.045)."""
    ruta = DATOS / f"{nombre}.csv"
    return pd.read_csv(ruta) if ruta.exists() else None


def anios_disponibles() -> list[int]:
    t = tabla("rango_historico")
    return sorted(int(a) for a in t["anio"].unique()) if t is not None else []
