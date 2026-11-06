FROM docker:29-cli AS dockercli
FROM python:3.12-slim-bookworm
COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker
WORKDIR /app
COPY pyproject.toml /app/
COPY requirements.lock /app/
COPY leanbenchmark /app/leanbenchmark
RUN pip install --no-cache-dir -r requirements.lock && pip install --no-cache-dir --no-deps .
COPY runner/app.py /app/runner/app.py
EXPOSE 18081
CMD ["uvicorn", "runner.app:app", "--host", "0.0.0.0", "--port", "18081", "--no-access-log"]
