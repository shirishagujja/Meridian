FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/services/enrichment-service

COPY services/enrichment-service/requirements.txt ./services/enrichment-service/requirements.txt
RUN pip install --no-cache-dir -r services/enrichment-service/requirements.txt

COPY libs ./libs
COPY services/enrichment-service ./services/enrichment-service

WORKDIR /app/services/enrichment-service

CMD ["python", "-m", "app.main"]
