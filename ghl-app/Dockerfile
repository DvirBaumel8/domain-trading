# Build from the REPO ROOT: docker build -f ghl-app/Dockerfile .
FROM python:3.13-slim
ARG GIT_SHA=unknown
ENV PYTHONUNBUFFERED=1 GIT_SHA=$GIT_SHA
RUN useradd --create-home --uid 10001 app && mkdir /data && chown app:app /data
WORKDIR /app
COPY ghl-app/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY --chown=app:app libs/py/ghl_common /app/ghl_common
COPY --chown=app:app libs/py/opslog /app/opslog
COPY --chown=app:app libs/py/aicore /app/aicore
COPY --chown=app:app ghl-app /app
USER app
EXPOSE 8080
CMD ["python3", "app.py"]
