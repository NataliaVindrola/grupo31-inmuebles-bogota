# Tablero conectado a la API, en Docker y desplegado en EC2 (parte de Jorge)

Fecha: 2026-11-22. Entrega final: martes 24 de noviembre de 2026. Rama de trabajo: `tablero-jorge` (parte de `origin/api-fastapi`).

## Intención

El inversionista debe responder "¿en qué 3 a 5 segmentos concentro la búsqueda?" sin combinar pantallas a mano (retroalimentación del tutor). Además, el tablero debe usar los modelos **a través de la API**, correr en Docker y estar desplegado en la nube. La nota es individual: la parte de Jorge debe verse en commits, capturas y documentos.

## Objetivos

1. Pantalla 1 integrada: ranking de 3 a 5 segmentos y mapa de calor zona × rango, juntos.
2. El tablero obtiene ranking, rango de una oferta y probabilidad de reventa llamando a la API (`/segmentos`, `/rango`, `/reventa`, `/health`).
3. `dashboard/Dockerfile` y `docker-compose.yml` que levantan API + tablero.
4. Tablero y API corriendo en la EC2 de Jorge (Learner Lab), con capturas que muestren usuario e IP.
5. Documentos: sección del tablero del reporte (v3), secciones 1.1 a 1.7 del manual de instalación (v3) y manual de usuario.

## No objetivos y antiobjetivos

- No se modifica la API de Natalia ni `dashboard/servicios.py` (lo importa la API).
- No se agregan endpoints nuevos ni se cambian los modelos.
- No se usa HTTPS, autenticación, Elastic IP ni dominio.
- Antiobjetivo: que el tablero siga funcionando "por detrás" con los modelos locales y la API sea decorativa. Si la API cae, el tablero lo avisa; no recurre a un modelo local.
- Lenguaje: referencia histórica, sin "compre aquí", sin promesas de rentabilidad (criterio heredado de la Entrega 1).

## Restricciones

- Dos días hábiles. Learner Lab con créditos limitados: la instancia se detiene, no se termina.
- El mapa de calor y las curvas de liquidez no tienen endpoint; salen de `dashboard/data/*.csv` dentro de la imagen del tablero (decisión de Jorge).
- scikit-learn 1.9.x solo importa para la API; la imagen del tablero no necesita scikit-learn ni los modelos.
- Commits y PR propios, para que cuenten. El PR va a `main` cuando Natalia integre `api-fastapi` (si no, contra `api-fastapi`).

## Enfoques considerados

| Enfoque | Qué implica | Costo |
|---|---|---|
| A. Ranking arriba y mapa debajo, con las celdas del ranking resaltadas y numeradas | Una sola pantalla responde la pregunta; el mapa da contexto y muestra segmentos descartados | Algo más de código en la pantalla 1 |
| B. Solo el mapa, con la liquidez en el texto de cada celda | Menos código | La respuesta "3 a 5 segmentos" queda implícita; texto de celda saturado |
| C. Pestañas dentro de la pantalla 1 | Separa ranking y mapa | Vuelve a obligar a combinar vistas, lo que el tutor criticó |

**Elegido: A** (Jorge pidió ranking y mapa en conjunto).

## Diseño

**Pantalla 1, "Segmentos".** Control de cantidad (3 a 5, por defecto 5). Tabla de ranking con posición, zona, rango de valor (M$), retorno real anual con intervalo del 90 %, n y probabilidad de reventa a 3 años de la zona. Debajo, el mapa de calor existente; las celdas del ranking llevan el número de posición. Texto del criterio que devuelve la API y las advertencias existentes (valorización de 2022 y 2023; no es avalúo; n < 100 no concluyente). Cada cifra con su n e intervalo.

**Pantalla 2, "Liquidez".** Curvas y tabla desde CSV, sin cambios. La estimación de reventa de un predio pasa a `POST /reventa`.

**Pantalla 3, "Rango de una oferta".** Una llamada a `POST /rango` entrega el histórico y el rango del modelo; la gráfica actual se conserva.

**Cliente.** `dashboard/cliente_api.py`, con `requests`, URL base en la variable `API_URL` (por defecto `http://localhost:8001/api/v1`), tiempo de espera corto y errores traducidos a un aviso en pantalla (422, 404, 503, sin conexión). Expone también `tabla()`, `ZONAS` y `TIPOS_PREDIO`, para que las pantallas dejen de importar `servicios.py` y la imagen del tablero sea liviana. El encabezado muestra el estado de la API y la versión del modelo (`/health`).

**Docker.** `dashboard/Dockerfile` (python:3.13-slim, usuario sin privilegios, gunicorn en el puerto 8050, solo `dashboard/` y su `requirements.txt`). `docker-compose.yml` en la raíz con los servicios `api` (el Dockerfile de Natalia, puerto 8001, con healthcheck) y `tablero` (`API_URL=http://api:8001/api/v1`, `depends_on` con condición saludable, `restart: unless-stopped`).

**EC2.** Instancia propia de Jorge, Ubuntu 24.04, `t3.medium`; puertos 8050 (y 8001 para `/docs`). Docker, clonado de la rama, `docker compose up -d --build`, verificación de `/health` y del tablero desde internet. Al terminar, se detiene.

**Pruebas.** pytest sobre `cliente_api` y sobre las funciones que arman cada pantalla, con la API simulada. Prueba extremo a extremo local con `docker compose up`.

**Documentos.** Reporte v3: viñeta "cambios en el tablero", sección "Tablero, resultados y conclusiones" y la fila de Jorge en la tabla de equipo. Manual de instalación v3: 1.1 a 1.7, con la conexión a la API explicada para compose y para API remota. Manual de usuario nuevo. Capturas en `docs/capturas/jorge_*.png`.

## Criterios de éxito

- `docker compose up --build` deja el tablero en `localhost:8050` y la API en `localhost:8001`; las tres pantallas cargan.
- Con la API detenida, el tablero muestra un aviso en las pantallas y no falla.
- El ranking de la pantalla 1 coincide con `GET /segmentos?n=…`.
- Tablero accesible por la IP pública de la EC2; captura con usuario e IP.
- Documentos sin marcas "por completar".

## Queda para quien construya

Estilos exactos del ranking y la numeración sobre el mapa; nombres de variables internas; detalles del healthcheck; formato de los pantallazos y del manual de usuario.

## Pendientes externos

- La guía de la entrega final no está en las carpetas; al aparecer, validar entregables y límite de páginas.
- Natalia debe integrar `api-fastapi` a `main` para el PR definitivo.
