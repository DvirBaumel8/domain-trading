FROM python:3.13-slim
ARG GIT_SHA=unknown
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 GIT_SHA=$GIT_SHA
WORKDIR /app
COPY repo/ai-visibility-check/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY repo/ai-visibility-check/ /app/
COPY repo/libs/py/aicore /app/aicore
COPY repo/libs/py/opslog /app/opslog
RUN command -v openssl >/dev/null || (apt-get update && apt-get install -y --no-install-recommends openssl && rm -rf /var/lib/apt/lists/*)
RUN python3 -m compileall -q site engine && useradd -r -u 10001 avc && mkdir -p /data && chown avc /data && chown avc /app/site/data && mkdir -p /data/run && chown avc /data/run
USER avc
ENV ORDERS_LOCAL_DIR=/data/private-orders PORT=8080
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=4)"
CMD ["python3","site/server.py","--free-run","--host","0.0.0.0"]
