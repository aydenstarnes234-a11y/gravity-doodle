# Hosted build: React dashboard + Flask API in one container.
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
COPY secondbrain/ secondbrain/
COPY --from=web /web/dist web/dist
ENV SECOND_BRAIN_DB=/tmp/second-brain/brain.db \
    SECOND_BRAIN_SECURE_COOKIES=1 \
    PYTHONUNBUFFERED=1
# One worker: SQLite and the login lockout live in this process.
CMD ["sh", "-c", "gunicorn --workers 1 --threads 4 --bind 0.0.0.0:${PORT:-10000} secondbrain.wsgi:app"]
