# One image for the API, the worker, the setup step and the simulators.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MIGRATIONS_DIR=/app/db/migrations WEB_DIR=/app/web
WORKDIR /app
RUN useradd --system --uid 10001 --home-dir /app civicloop && install -d -o civicloop /data

COPY requirements.lock ./
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir --no-deps .
COPY db ./db
COPY data ./data
COPY web ./web
COPY docs/product/project-log.json ./docs/product/project-log.json

USER civicloop
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=6 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"]
# Only the web server in front can reach this port, so its address headers are trusted.
CMD ["uvicorn", "--factory", "civicloop.api.app:create_app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--proxy-headers", "--forwarded-allow-ips", "*"]
