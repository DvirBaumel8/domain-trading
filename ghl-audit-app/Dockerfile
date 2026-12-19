# Build from the REPO ROOT: docker build -f ghl-audit-app/Dockerfile .
FROM python:3.12-slim
ARG GIT_SHA=unknown
ENV PYTHONUNBUFFERED=1 GIT_SHA=$GIT_SHA
RUN useradd --create-home --uid 10001 app && mkdir /data && chown app:app /data
WORKDIR /app
COPY ghl-audit-app/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY --chown=app:app libs/py/ghl_common /app/ghl_common
COPY --chown=app:app libs/py/opslog /app/opslog
COPY --chown=app:app libs/py/aicore /app/aicore
COPY --chown=app:app ghl-audit-app /app
USER app
EXPOSE 8090
CMD ["python3", "app.py", "--host", "0.0.0.0", "--port", "8090"]
