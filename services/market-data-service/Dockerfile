FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/services/market-data-service

COPY services/market-data-service/requirements.txt ./services/market-data-service/requirements.txt
RUN pip install --no-cache-dir -r services/market-data-service/requirements.txt

COPY libs ./libs
COPY services/market-data-service ./services/market-data-service

WORKDIR /app/services/market-data-service

CMD ["python", "-m", "app.main"]
