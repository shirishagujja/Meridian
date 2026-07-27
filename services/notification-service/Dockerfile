FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/services/notification-service

COPY services/notification-service/requirements.txt ./services/notification-service/requirements.txt
RUN pip install --no-cache-dir -r services/notification-service/requirements.txt

COPY libs ./libs
COPY services/notification-service ./services/notification-service

WORKDIR /app/services/notification-service

CMD ["python", "-m", "app.main"]
