# Tablero (Dash)

Responsable: Jorge. Tres pantallas según `mockup/mockup_tablero.html`. El tablero consulta los modelos y el ranking a través de la API (`app/`); el mapa de calor y las curvas de liquidez salen de las tablas de `dashboard/data/`.

```
dashboard/
├── app.py          # aplicación Dash: encabezado con el estado de la API y navegación (server para gunicorn)
├── cliente_api.py  # ÚNICO módulo que habla con la API (/health, /segmentos, /rango, /reventa) y lee los CSV de data/
├── estado.py       # indicador "API conectada · modelo X" del encabezado
├── formato.py      # coma decimal y punto de miles
├── pages/          # segmentos.py (ranking + mapa), liquidez.py, oferta.py: una pantalla por archivo
├── assets/         # style.css
├── data/           # tablas que genera `python -m src.tablas` (mapa de calor, curvas, percentiles)
├── tests/          # pytest con la API simulada
├── servicios.py    # lo usa la API (app/api.py), no el tablero
├── Dockerfile      # imagen del tablero (gunicorn, puerto 8050)
└── requirements.txt
```

## Variables de entorno

| Variable | Por defecto | Uso |
|---|---|---|
| `API_URL` | `http://localhost:8001/api/v1` | Dirección base de la API. En docker compose es `http://api:8001/api/v1` |
| `PORT` | `8050` | Puerto del tablero |
| `DASH_DEBUG` | (sin definir) | `1` activa el modo de depuración de Dash |

## Correr

Con docker compose, desde la raíz del repositorio (levanta la API y el tablero):

```
docker compose up -d --build     # tablero en http://localhost:8050, API en http://localhost:8001/docs
```

Sin Docker, con la API ya corriendo en `localhost:8001`:

```
pip install -r dashboard/requirements.txt
python dashboard/app.py          # http://localhost:8050
```

Si la API no responde, el encabezado dice "API no disponible" y cada pantalla muestra un aviso; al volver la API basta con recargar la página.

## Pruebas

```
pip install -r dashboard/requirements.txt pytest
python -m pytest dashboard/tests -v
```
