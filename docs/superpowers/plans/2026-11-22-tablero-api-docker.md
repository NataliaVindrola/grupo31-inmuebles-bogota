# Tablero conectado a la API, en Docker y desplegado en EC2: plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** que el tablero Dash consuma la API de Natalia (ranking, rango, reventa), con la pantalla 1 integrada (ranking + mapa), corra con `docker compose` junto a la API y quede desplegado en la EC2 de Jorge, con sus documentos.

**Architecture:** `dashboard/cliente_api.py` es el único módulo del tablero que habla HTTP con la API y que lee los CSV de `dashboard/data/`; las pantallas arman sus resultados con funciones puras (probables con pruebas) y callbacks delgados. `dashboard/servicios.py` no se toca (lo importa la API). Un `docker-compose.yml` en la raíz levanta `api` (Dockerfile de Natalia) y `tablero` (nuevo Dockerfile), que se hablan por la red de Docker.

**Tech Stack:** Python 3.13, Dash 3 + Plotly 6, requests, gunicorn, pytest, Docker Compose, AWS EC2 (Ubuntu 24.04).

**Spec:** `docs/superpowers/specs/2026-11-22-tablero-api-docker-design.md`

## Global Constraints

- Rama `tablero-jorge` (parte de `origin/api-fastapi`); PR a `main` cuando Natalia integre `api-fastapi`, si no contra `api-fastapi`.
- No modificar `app/`, `dashboard/servicios.py`, `paquete-modelo/` ni `models/`.
- Endpoints de la API bajo `/api/v1`: `GET /health`, `POST /rango` (`zona`, `anio`, `precio_musd`), `POST /reventa` (`zona`, `tipo_predio`, `ventas_previas`), `GET /segmentos?n=3..5`. La API usa el puerto 8001; el tablero, el 8050.
- URL base de la API en la variable de entorno `API_URL` (por defecto `http://localhost:8001/api/v1`); en compose, `http://api:8001/api/v1`.
- Si la API falla, el tablero muestra un aviso (clase CSS `aviso`) y no recurre a un modelo local.
- Lenguaje: "referencia histórica, no un avalúo"; sin "compre aquí", sin promesas de rentabilidad ni acusaciones de fraude. Cada cifra con su n e intervalo del 90 %; n < 100 es "no concluyente".
- Imagen del tablero sin scikit-learn ni modelos; usuario sin privilegios; `python:3.13-slim`.
- Commits en español, en el estilo del repo (verbo en presente: "Agrega…"), terminados con la línea `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`. Un commit por tarea como mínimo.
- EC2: Ubuntu 24.04, `t3.medium`, puertos 8050 y 8001; al terminar se detiene, no se termina.
- Las pruebas corren en un entorno virtual `.venv` en la raíz (ya ignorado por git): `py -3.13 -m venv .venv`, `.venv\Scripts\python -m pip install -r dashboard/requirements.txt pytest`. Se ejecutan desde la raíz con `.venv\Scripts\python -m pytest dashboard/tests -v`.

## Review Focus

1. `/segmentos` devuelve menos de `n` segmentos (pocos pasan el filtro) o ninguno: la tabla muestra los que hay y, si no hay, un mensaje; no falla. (Tarea 2)
2. Precio de la oferta vacío, 0 o negativo, y años sin histórico (la API responde 404): el aviso explica el motivo y no aparece un error de Dash. (Tarea 4)
3. API caída, lenta (tiempo de espera) o respondiendo 503: cada pantalla muestra el aviso con la URL consultada. (Tareas 1, 2, 3, 4)
4. Ventas previas vacío o fuera de 0 a 50 en la pantalla 2: se trata como 0 o se avisa; no se envía una petición inválida. (Tarea 3)
5. El tablero arranca antes que la API (orden de arranque en compose): las pantallas consultan al cargarse, así que se recuperan al recargar sin reiniciar. (Tareas 1 y 5)

---

## Mapa de archivos

| Archivo | Responsabilidad |
|---|---|
| `dashboard/cliente_api.py` (nuevo) | HTTP con la API, lectura de CSV, constantes `ZONAS` y `TIPOS_PREDIO` |
| `dashboard/pages/segmentos.py` | Pantalla 1: ranking + mapa de calor |
| `dashboard/pages/liquidez.py` | Pantalla 2: curvas (CSV) y reventa por la API |
| `dashboard/pages/oferta.py` | Pantalla 3: rango por la API |
| `dashboard/app.py` | Encabezado con estado de la API |
| `dashboard/assets/style.css` | Estilos del ranking y del estado de la API |
| `dashboard/tests/` (nuevo) | `conftest.py`, `test_cliente_api.py`, `test_segmentos.py`, `test_liquidez.py`, `test_oferta.py` |
| `dashboard/requirements.txt` (nuevo) | Dependencias del tablero |
| `dashboard/Dockerfile`, `.dockerignore` (nuevos) | Imagen del tablero |
| `docker-compose.yml` (nuevo) | API + tablero |
| `docs/capturas/jorge_*.png` | Soportes |

---

### Task 1: Cliente de la API

**Files:**
- Create: `dashboard/cliente_api.py`, `dashboard/requirements.txt`, `dashboard/tests/__init__.py`, `dashboard/tests/conftest.py`, `dashboard/tests/test_cliente_api.py`

**Interfaces:**
- Produces (todo en `cliente_api`):
  - `ZONAS = ["Norte", "Centro", "Sur"]`, `TIPOS_PREDIO = ["URBANO", "RURAL", "SIN INFORMACION"]`
  - `class ErrorAPI(Exception)`; el mensaje legible es `str(e)`
  - `base_url() -> str` (lee `API_URL` en cada llamada, sin barra final)
  - `salud() -> dict`, `segmentos(n: int = 5) -> dict`, `rango(zona: str, anio: int, precio_musd: float) -> dict`, `reventa(zona: str, tipo_predio: str, ventas_previas: int) -> dict`; devuelven el JSON de la API o lanzan `ErrorAPI`
  - `tabla(nombre: str) -> pd.DataFrame | None` (lee `dashboard/data/<nombre>.csv`)
  - `anios_disponibles() -> list[int]` (años de `rango_historico`)

- [ ] **Step 1: Preparar el entorno y escribir `dashboard/requirements.txt`**: `dash>=3.0,<4`, `plotly>=6.0`, `pandas>=2.2,<3`, `requests>=2.32`, `gunicorn>=23`. Crear `.venv` e instalar (ver restricciones). `conftest.py` agrega `dashboard/` al `sys.path` (las pantallas hacen `import cliente_api`) y define el fixture `falsa_api(monkeypatch)` que reemplaza `requests.get` y `requests.post` en `cliente_api` por respuestas programables (código de estado + JSON, o una excepción).

- [ ] **Step 2: Escribir las pruebas que fallan** en `test_cliente_api.py`:
  - `test_segmentos_envia_n_y_devuelve_json`: con respuesta 200, `segmentos(3)` pide `GET {base}/segmentos` con `params={"n": 3}` y devuelve el JSON.
  - `test_rango_envia_cuerpo`: `rango("Sur", 2023, 520)` hace `POST {base}/rango` con `json={"zona": "Sur", "anio": 2023, "precio_musd": 520}`.
  - `test_errores_se_traducen` (parametrizada): 404 con `{"detail": "No hay datos históricos para Sur en 2025."}` → `ErrorAPI` cuyo mensaje contiene ese detalle; 422 → mensaje que empieza con "Entrada no válida"; 503 → contiene "no está disponible"; `requests.ConnectionError` y `requests.Timeout` → mensaje que contiene la URL base.
  - `test_base_url_usa_variable_de_entorno`: con `API_URL="http://api:8001/api/v1/"` devuelve `"http://api:8001/api/v1"`.
  - `test_tabla_inexistente_devuelve_none` y `test_anios_disponibles` (con la tabla real: `[2021, 2022, 2023]`).

- [ ] **Step 3: Ejecutar y verificar que fallan**: `.venv\Scripts\python -m pytest dashboard/tests/test_cliente_api.py -v` → FAIL (`ModuleNotFoundError: cliente_api`).

- [ ] **Step 4: Implementar `dashboard/cliente_api.py`** con las firmas de Interfaces. Tiempo de espera de 5 s en cada petición. `tabla` y `anios_disponibles` replican la lectura de CSV de `servicios.py` (fracciones, sin conversión).

- [ ] **Step 5: Ejecutar y verificar que pasan**: mismo comando → todas PASS.

- [ ] **Step 6: Commit**: `git add dashboard/cliente_api.py dashboard/requirements.txt dashboard/tests` → "Agrega cliente HTTP de la API para el tablero".

---

### Task 2: Pantalla 1 integrada (ranking + mapa)

**Files:**
- Modify: `dashboard/pages/segmentos.py`, `dashboard/assets/style.css`
- Test: `dashboard/tests/test_segmentos.py`

**Interfaces:**
- Consumes: `cliente_api.segmentos(n) -> dict` con `criterio` y `segmentos` (lista de `posicion, zona, q, rango_min_musd, rango_max_musd, n, retorno_real_anual, ic_inf, ic_sup, prob_reventa_3a_zona`), `cliente_api.tabla("segmentos")`, `cliente_api.ErrorAPI`.
- Produces (en `pages/segmentos.py`):
  - `filas_ranking(segmentos: list[dict]) -> list[dict]` con claves de texto ya formateadas: `posicion`, `segmento` (p. ej. `"Norte · Q2 (90–129 M$)"`), `retorno` (`"+17,7 %"`), `intervalo` (`"11,5 % a 19,9 %"`), `n`, `reventa_3a`.
  - `figura_mapa(df: pd.DataFrame, ranking: list[dict]) -> go.Figure`: el mapa actual; las celdas del ranking llevan su posición como `#1`, `#2`… en el texto y un borde.
  - `layout(**_)` y un callback `actualizar_ranking(n)` sobre un control `dcc.Slider` (id `seg-n`, 3 a 5, valor 5).

- [ ] **Step 1: Pruebas que fallan** en `test_segmentos.py`:
  - `test_filas_ranking_formatea`: con el primer segmento real de `/segmentos` (Norte, q 2, 0.1774, IC 0.1151–0.1991, n 206, prob 0.0778) → `retorno == "+17,7 %"`, `intervalo == "11,5 % a 19,9 %"`, `reventa_3a == "7,8 %"`, `segmento` contiene `"Norte"` y `"Q2"`.
  - `test_figura_mapa_marca_ranking`: `figura_mapa(tabla_real, ranking)` devuelve una figura cuyo texto de la celda (Norte, Q2) contiene `"#1"` y el de una celda fuera del ranking no.
  - `test_layout_con_api_caida` (Review Focus 3): con `falsa_api` lanzando `ErrorAPI`, `layout()` incluye un elemento con clase `aviso` y el mapa de calor sigue presente.
  - `test_ranking_vacio_o_corto` (Review Focus 1): `filas_ranking([]) == []`; el callback con respuesta de 2 segmentos y `n=5` devuelve 2 filas; con lista vacía devuelve un mensaje, no una tabla.

- [ ] **Step 2: Ejecutar y verificar que fallan**.

- [ ] **Step 3: Implementar** `filas_ranking`, `figura_mapa` (reutiliza el código actual del mapa) y el `layout` con: título "¿Dónde concentrar la búsqueda?", control de cantidad, `html.Table` (clase `tabla`) del ranking, texto del `criterio` devuelto por la API, mapa debajo y las notas existentes (valorización de 2022 y 2023, no es avalúo, n < 100 no concluyente). Formato porcentual con coma decimal. Estilos mínimos para el ranking en `style.css`.

- [ ] **Step 4: Ejecutar y verificar que pasan**; `python -m pytest dashboard/tests -v` completo en verde.

- [ ] **Step 5: Verificación visual**: `python -m uvicorn app.main:app --port 8001` en una terminal (requiere `pip install -r requirements-api.txt` y el `.whl`; si no se puede, usar un servidor de pruebas que devuelva el JSON de ejemplo) y `python dashboard/app.py`; abrir `http://localhost:8050` y comprobar el ranking y el mapa.

- [ ] **Step 6: Commit**: "Integra el ranking de segmentos de la API con el mapa de calor en la pantalla 1".

---

### Task 3: Pantalla 2 con reventa por la API

**Files:**
- Modify: `dashboard/pages/liquidez.py`
- Test: `dashboard/tests/test_liquidez.py`

**Interfaces:**
- Consumes: `cliente_api.reventa(zona, tipo_predio, ventas_previas) -> dict` (claves `prob_reventa_3a`, `prob_zona_3a`), `cliente_api.tabla`, `ZONAS`, `TIPOS_PREDIO`, `ErrorAPI`.
- Produces: `estimar(zona, tipo, previas) -> html.Div | html.P` (el callback existente, ahora con la API; `previas` `None` o vacío cuenta como 0).

- [ ] **Step 1: Pruebas que fallan**:
  - `test_estimar_muestra_probabilidad`: con `falsa_api` respondiendo `{"prob_reventa_3a": 0.1062, "prob_zona_3a": 0.0778, ...}`, el resultado contiene `"10,6 %"` y `"7,8 %"`.
  - `test_estimar_previas_vacio_envia_cero` (Review Focus 4): `estimar("Sur", "URBANO", None)` llama a la API con `ventas_previas=0`.
  - `test_estimar_previas_fuera_de_rango`: con 99 devuelve el aviso "entre 0 y 50" sin llamar a la API.
  - `test_estimar_api_caida`: devuelve un elemento con clase `aviso`.

- [ ] **Step 2: Ejecutar y verificar que fallan**.

- [ ] **Step 3: Implementar**: reemplazar `servicios` por `cliente_api` en toda la página; el control de ventas previas pasa a `max=50`; `estimar` valida el rango y traduce `ErrorAPI` a un aviso. El texto aclaratorio (AUC apenas supera la tasa por zona) se conserva.

- [ ] **Step 4: Ejecutar y verificar que pasan**; suite completa en verde.

- [ ] **Step 5: Commit**: "Pantalla de liquidez consulta la reventa a la API".

---

### Task 4: Pantalla 3 con rango por la API

**Files:**
- Modify: `dashboard/pages/oferta.py`
- Test: `dashboard/tests/test_oferta.py`

**Interfaces:**
- Consumes: `cliente_api.rango(zona, anio, precio_musd) -> dict` (claves `estado`, `historico` con `p10, p25, p50, p75, p90, n, mes_ref`, y `modelo` con `p10, p50, p90` o `None`), `cliente_api.anios_disponibles()`, `ZONAS`, `ErrorAPI`.
- Produces: `mostrar(zona, anio, precio) -> html.Div | html.P` (callback existente; devuelve el mismo contenido que hoy: veredicto, gráfica de dos filas, textos). El estado del modelo (`m["estado"]`) se calcula en la página comparando el precio con `modelo.p10` y `modelo.p90`.

- [ ] **Step 1: Pruebas que fallan**:
  - `test_mostrar_veredicto`: con la respuesta de ejemplo de Natalia (Sur, 2023, 520 → "por encima del rango", histórico p90 339,5), el resultado contiene "por encima del rango" y "21.360" (n con punto de miles).
  - `test_mostrar_sin_modelo`: con `modelo: None` aparece el texto de aviso del modelo y no falla.
  - `test_mostrar_precio_invalido` (Review Focus 2): `None` → pide escribir un precio; `0` y `-5` → aviso "mayor que 0" sin llamar a la API.
  - `test_mostrar_sin_historico`: 404 → aviso con el detalle de la API.

- [ ] **Step 2: Ejecutar y verificar que fallan**.

- [ ] **Step 3: Implementar**: `servicios` → `cliente_api`; una sola llamada a `cliente_api.rango` en lugar de `rango_oferta` + `rango_modelo`; adaptar la lectura de claves (`r["historico"]`, `r["modelo"]`). `ANIOS` viene de `cliente_api.anios_disponibles()` con respaldo `[2021, 2022, 2023]`.

- [ ] **Step 4: Ejecutar y verificar que pasan**; suite completa en verde. Confirmar con `grep -rn "import servicios" dashboard/pages dashboard/app.py` que ya no queda ningún uso.

- [ ] **Step 5: Commit**: "Pantalla de rango consulta el histórico y el modelo a la API".

---

### Task 5: Estado de la API en el encabezado y arranque con gunicorn

**Files:**
- Modify: `dashboard/app.py`, `dashboard/assets/style.css`
- Test: `dashboard/tests/test_app.py`

**Interfaces:**
- Consumes: `cliente_api.salud() -> dict` (`name`, `api_version`, `model_version`), `ErrorAPI`.
- Produces: `estado_api() -> html.Span` en `app.py`, usado en el encabezado; la capa de la app se construye con un `layout` como función, de modo que se consulta en cada carga de página (Review Focus 5). `server` sigue expuesto para gunicorn (`app:server`).

- [ ] **Step 1: Pruebas que fallan**: `test_estado_api_disponible` (con `falsa_api`: contiene "modelo 1.0.0"); `test_estado_api_caida` (contiene "API no disponible" y la clase `estado-caida`).
- [ ] **Step 2: Ejecutar y verificar que fallan**.
- [ ] **Step 3: Implementar** `estado_api()` y convertir `app.layout` en función. Clases CSS `estado-ok` y `estado-caida` en `style.css`.
- [ ] **Step 4: Ejecutar y verificar que pasan**; luego `python -m gunicorn app:server -b :8050` desde `dashboard/` y comprobar `http://localhost:8050`.
- [ ] **Step 5: Commit**: "Muestra el estado de la API en el encabezado del tablero".

---

### Task 6: Docker y compose

**Files:**
- Create: `dashboard/Dockerfile`, `.dockerignore`, `docker-compose.yml`

**Interfaces:**
- Consumes: `Dockerfile` raíz de la API (puerto 8001), `dashboard/requirements.txt`.
- Produces: servicios `api` y `tablero`; el tablero queda en `http://localhost:8050`, la API en `http://localhost:8001`.

- [ ] **Step 1: Escribir `dashboard/Dockerfile`**: `python:3.13-slim`; usuario `dash-user`; `WORKDIR /opt/app`; instala `dashboard/requirements.txt`; copia `dashboard/` (menos `tests/` y `__pycache__`, vía `.dockerignore`) a `/opt/app`; `ENV PORT=8050 API_URL=http://api:8001/api/v1`; `EXPOSE 8050`; `CMD gunicorn app:server -b 0.0.0.0:$PORT` (forma `sh -c` para expandir la variable). Contexto de construcción: la raíz del repositorio.
- [ ] **Step 2: Escribir `.dockerignore`** (raíz): `.git`, `.venv`, `data/`, `notebooks/`, `mlruns/`, `**/__pycache__`, `dashboard/tests`, `docs/`. Comprobar que no excluye nada que el Dockerfile de la API copie (`app/`, `src/`, `dashboard/servicios.py`, `dashboard/data/`, `models/`, `paquete-modelo/dist/`).
- [ ] **Step 3: Escribir `docker-compose.yml`**: `api` con `build: .`, `ports: ["8001:8001"]`, `restart: unless-stopped`, `healthcheck` con `python -c "import urllib.request; urllib.request.urlopen('http://localhost:8001/api/v1/health')"` (`interval: 10s`, `retries: 10`); `tablero` con `build: {context: ., dockerfile: dashboard/Dockerfile}`, `environment: API_URL=http://api:8001/api/v1`, `ports: ["8050:8050"]`, `depends_on: {api: {condition: service_healthy}}`, `restart: unless-stopped`.
- [ ] **Step 4: Verificar**: `docker compose up -d --build` termina sin error; `docker compose ps` muestra ambos servicios `Up` y la API `healthy`; `curl localhost:8001/api/v1/health` responde `model_version` `1.0.0`; `curl -I localhost:8050` responde 200.
- [ ] **Step 5: Verificar recuperación**: `docker compose stop api`, recargar `http://localhost:8050` → avisos y encabezado "API no disponible", sin error; `docker compose start api`, recargar → vuelve a funcionar.
- [ ] **Step 6: Commit**: "Agrega Dockerfile del tablero y docker compose con la API".

---

### Task 7: Prueba extremo a extremo local y capturas

**Files:**
- Create: `docs/capturas/jorge_D1_compose_local.png`, `jorge_D2_pantalla1_ranking_mapa.png`, `jorge_D3_pantalla2_reventa.png`, `jorge_D4_pantalla3_rango.png`, `jorge_D5_api_caida.png`

- [ ] **Step 1**: con `docker compose up` activo, recorrer las tres pantallas (ranking con `n=3` y `n=5`; reventa de "Sur, URBANO, 2 ventas"; oferta de Sur, 2023, 520 → "por encima del rango" con modelo p10 ≈ 78,8, p50 ≈ 168,2, p90 ≈ 345,7) y confirmar que el ranking coincide con `curl "localhost:8001/api/v1/segmentos?n=5"`.
- [ ] **Step 2**: tomar las cinco capturas (terminal con `docker compose ps`, tres pantallas y el aviso con la API detenida) y guardarlas con los nombres de arriba.
- [ ] **Step 3: Commit**: "Agrega capturas del tablero y la API en Docker local".

---

### Task 8: Despliegue en la EC2 de Jorge

**Files:**
- Create: `docs/capturas/jorge_E1_ec2_consola.png`, `jorge_E2_ec2_compose.png`, `jorge_E3_tablero_publico.png`

- [ ] **Step 1**: en el Learner Lab, lanzar una instancia `t3.medium`, Ubuntu 24.04, 20 GB, con security group que permita 22, 8050 y 8001; anotar la IPv4 pública.
- [ ] **Step 2**: por EC2 Instance Connect: `sudo apt update && sudo apt install -y docker.io docker-compose-v2`, `sudo systemctl enable --now docker`, `sudo usermod -aG docker ubuntu`, reconectar.
- [ ] **Step 3**: `git clone -b tablero-jorge https://github.com/NataliaVindrola/grupo31-inmuebles-bogota.git && cd grupo31-inmuebles-bogota && docker compose up -d --build` (la rama debe estar subida con `git push -u origin tablero-jorge` antes).
- [ ] **Step 4: Verificar**: `docker compose ps` con ambos servicios `Up`; `curl localhost:8001/api/v1/health` en la instancia; desde el navegador local, `http://IP:8050` muestra las tres pantallas y `http://IP:8001/docs` abre.
- [ ] **Step 5**: capturas con la IP visible en la barra del navegador y el usuario en la terminal. **No** terminar la instancia al finalizar: `Instance state > Stop`.
- [ ] **Step 6: Commit** de las capturas: "Agrega capturas del despliegue del tablero en EC2".

---

### Task 9: Documentos y cierre

**Files:**
- Modify: `dashboard/README.md`; `Semana 8/Entrega final proyecto/Reporte_principal_Grupo31-v3.docx`; `Semana 8/Entrega final proyecto/Manual_instalacion_Grupo31-v3.docx`
- Create: `Semana 8/Entrega final proyecto/Manual_usuario_Grupo31-v3.docx`

- [ ] **Step 1: `dashboard/README.md`**: estructura actual, variables (`API_URL`, `PORT`), cómo correr en local, con Docker y con compose; mencionar que `servicios.py` lo usa la API.
- [ ] **Step 2: Reporte v3**: completar la viñeta "[Jorge: cambios en el tablero]", la sección "Tablero, resultados y conclusiones (JORGE)" (pantallas, cómo se integra con la API, el despliegue con compose y las capturas con n e intervalo, limitaciones: IP cambiante, CSV en la imagen, sin autenticación) y la fila de Jorge en la tabla de equipo (actividades, evidencia: rama `tablero-jorge`, commits, PR, capturas). Respetar el estilo y límite de páginas del documento; pasar los textos por la skill humanizer.
- [ ] **Step 3: Manual de instalación v3**: secciones 1.1 a 1.7 (requisitos; instalación local; con Docker; conexión con la API, explicando que en compose es `http://api:8001/api/v1` y que solo con API remota se usa `http://IP_PUBLICA:8001/api/v1`; despliegue en EC2; verificación; problemas frecuentes), con la misma forma que la sección 2.
- [ ] **Step 4: Manual de usuario v3**: qué es el tablero, cómo leer cada pantalla (ranking, mapa, liquidez, rango de una oferta, estimación de reventa), qué significan n, intervalo y "no concluyente", y las advertencias de uso. Con las capturas de la Tarea 7.
- [ ] **Step 5: Exportar** los tres documentos a PDF y revisar que no quedan marcas "por completar".
- [ ] **Step 6: Push y PR**: `git push`, abrir el PR de `tablero-jorge` (a `main` si Natalia ya integró `api-fastapi`, si no contra `api-fastapi`); en la descripción, qué cambia y cómo se probó.

---

## Autoevaluación

- **Cobertura del diseño:** pantalla 1 integrada (T2), cliente y uso de la API (T1, T3, T4), estado de la API (T5), Docker y compose (T6), prueba local y capturas (T7), EC2 (T8), documentos y PR (T9). Sin brechas.
- **Consistencia de tipos:** las funciones de `cliente_api` se definen en T1 y T2 a T5 las usan con los mismos nombres y firmas; `ErrorAPI` se traduce en aviso en todas las pantallas.
- **Proporción:** las tareas dan firmas, nombres de prueba y valores de la API; no incluyen los cuerpos.
- **Pendientes externos (no son tareas de código):** la guía de la entrega final (validar entregables y límite de páginas al aparecer) y la integración de `api-fastapi` a `main` por Natalia.
