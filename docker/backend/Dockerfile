FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY attack_defense_bot/requirements.txt attack_defense_bot/requirements.txt
COPY server/requirements.txt server/requirements.txt

RUN pip install --no-cache-dir -r attack_defense_bot/requirements.txt \
    && pip install --no-cache-dir -r server/requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000"]
