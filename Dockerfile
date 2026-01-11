# Stage 1: Builder stage
FROM python:3.11-slim-bookworm AS builder

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app/.local/lib/python3.11/site-packages \
    PATH=/app/.local/bin:$PATH

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    postgresql-client \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .

# Установка зависимостей без --user
RUN pip install --no-cache-dir --prefix=/app/.local -r requirements.txt
# Stage 2: Production stage
FROM python:3.11-slim-bookworm AS production

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/home/appuser/.local/bin:/app/.local/bin:${PATH}" \
    PYTHONPATH="/app/.local/lib/python3.11/site-packages"

RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r appgroup && useradd -r -g appgroup -d /app -s /sbin/nologin appuser

WORKDIR /app

# Копируем зависимости из builder stage
COPY --from=builder /app/.local /app/.local

# Копируем код приложения
COPY --chown=appuser:appgroup . .

RUN mkdir -p /app/media /app/staticfiles && \
    chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "4", "--timeout", "120"]
