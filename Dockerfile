# ──────────────────────────────────────────────
#  My Chemical Macchiato — Dockerfile
#  "Empaquetando la miseria en un contenedor."
# ──────────────────────────────────────────────

FROM python:3.12-slim

# Etiquetas existenciales
LABEL maintainer="barista@mychemicalmacchiato.void" \
      description="Una cafetería emo. Dockerizada. Como todo lo inevitable." \
      version="0.1.0"

# Variables de entorno
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# Instalar dependencias primero (capa de caché)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el resto del código
COPY . .

# Exponer el puerto de la angustia
EXPOSE 8000

# Healthcheck — porque incluso en la oscuridad, queremos saber si estamos vivos
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/menu')" || exit 1

# Comando de inicio
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
