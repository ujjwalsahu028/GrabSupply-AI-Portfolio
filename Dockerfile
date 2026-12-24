FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/src ALLOW_Q=0
COPY requirements-service.txt .
RUN pip install --no-cache-dir -r requirements-service.txt && pip check
COPY src/grabsupply/ src/grabsupply/
COPY registry/v1/ registry/v1/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=3)"
CMD ["python","-m","uvicorn","grabsupply.api:app","--host","0.0.0.0","--no-access-log","--limit-concurrency","16"]
