FROM python:3.13-slim

# Usuario que ejecuta el tablero
RUN adduser --disabled-password --gecos '' dash-user

WORKDIR /opt/app

# Dependencias (sin scikit-learn ni modelos: el tablero habla con la API)
COPY dashboard/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Tablero: pantallas, estilos y las tablas de dashboard/data/ (mapa de calor y curvas de liquidez)
COPY dashboard/ .
RUN chown -R dash-user:dash-user /opt/app

USER dash-user

# Puerto del tablero y dirección de la API (en docker compose, el servicio "api")
ENV PORT=8050 \
    API_URL=http://api:8001/api/v1
EXPOSE 8050

CMD ["sh", "-c", "gunicorn app:server -b 0.0.0.0:${PORT} --workers 2 --timeout 60"]
