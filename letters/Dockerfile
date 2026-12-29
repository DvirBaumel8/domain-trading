# Build from the REPO ROOT: docker build -f letters/Dockerfile .
FROM python:3.13-slim
ARG GIT_SHA=unknown
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 GIT_SHA=$GIT_SHA LETTERS_DB=/data/letters.sqlite3
RUN useradd --create-home --uid 10001 app && mkdir /data && chown app:app /data
WORKDIR /app
COPY letters/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY libs/py/opslog /app/opslog
COPY letters /app
USER app
EXPOSE 8080
HEALTHCHECK --interval=60s --timeout=5s CMD ["python3", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=4)"]
CMD ["python3", "app.py", "--host", "0.0.0.0", "--port", "8080", "--tick-every", "300"]
