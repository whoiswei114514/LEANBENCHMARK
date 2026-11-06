FROM node:22-bookworm-slim AS frontend
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
WORKDIR /app
COPY pyproject.toml /app/
COPY requirements.lock /app/
COPY leanbenchmark /app/leanbenchmark
RUN pip install --no-cache-dir -r requirements.lock && pip install --no-cache-dir --no-deps . \
    && useradd --uid 10001 --create-home benchmark \
    && mkdir /data && chown benchmark:benchmark /data
COPY Title /app/Title
COPY --from=frontend /frontend/dist /app/frontend/dist
ENV DATA_DIR=/data
USER benchmark
EXPOSE 18765
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:18765/health')"
CMD ["uvicorn", "leanbenchmark.app:app", "--host", "0.0.0.0", "--port", "18765", "--no-access-log"]
