FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/services/anomaly-service

COPY services/anomaly-service/requirements.txt ./services/anomaly-service/requirements.txt
RUN pip install --no-cache-dir -r services/anomaly-service/requirements.txt

COPY libs ./libs
COPY services/anomaly-service ./services/anomaly-service

WORKDIR /app/services/anomaly-service

CMD ["python", "-m", "app.main"]
