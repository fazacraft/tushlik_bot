FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

# Place sources at /app/lunchbot so `import lunchbot.*` works
COPY . /app/lunchbot

WORKDIR /app/lunchbot

CMD ["sh", "-c", "alembic upgrade head && python -m lunchbot.bot"]
