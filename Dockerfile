FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CONFIG_FILE=/config/config.yml

WORKDIR /src

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY assets ./assets

LABEL org.opencontainers.image.title="Recursivarr" \
      org.opencontainers.image.description="Recursive deep-folder media scanner and direct importer for Radarr & Sonarr" \
      org.opencontainers.image.source="https://github.com/mrplusultra/recursivarr" \
      net.unraid.docker.icon="https://raw.githubusercontent.com/mrplusultra/recursivarr/main/assets/icon.png" \
      net.unraid.docker.webui="http://[IP]:[PORT:8787]/"

EXPOSE 8787

HEALTHCHECK --interval=60s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request; port=os.environ.get('HEALTH_PORT','8787'); urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=3)" || exit 1

ENTRYPOINT ["python", "-m", "app.main"]
