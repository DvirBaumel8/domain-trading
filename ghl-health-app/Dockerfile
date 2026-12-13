# Build from the REPO ROOT: docker build -f ghl-health-app/Dockerfile .
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
ENV HEALTH_DB=/data/health.db
RUN useradd --create-home --uid 10001 app && mkdir -p /data && chown app:app /data
WORKDIR /app
COPY ghl-health-app/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY --chown=app:app libs/py/ghl_common /app/ghl_common
COPY --chown=app:app libs/py/opslog /app/opslog
COPY --chown=app:app ghl-health-app /app
USER app
VOLUME /data
EXPOSE 8093
CMD ["python3", "app.py", "--port", "8093"]
