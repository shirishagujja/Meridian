FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/apps/core-api

COPY apps/core-api/requirements.txt ./apps/core-api/requirements.txt
RUN pip install --no-cache-dir -r apps/core-api/requirements.txt

COPY libs ./libs
COPY apps/core-api ./apps/core-api

WORKDIR /app/apps/core-api

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
