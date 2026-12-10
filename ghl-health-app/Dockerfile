FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1
ENV HEALTH_DB=/data/health.db
RUN useradd --create-home --uid 10001 app && mkdir -p /data && chown app:app /data
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY --chown=app:app . /app
USER app
VOLUME /data
EXPOSE 8093
CMD ["python3", "app.py", "--port", "8093"]
