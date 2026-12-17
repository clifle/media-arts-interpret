# Single-image deploy: build the React frontend, then serve it from the
# FastAPI backend so the whole platform runs as ONE service on ONE port.
# Used by render.yaml (Docker runtime) and any container host.

# 1) Build the frontend
FROM node:22-slim AS frontend
WORKDIR /fe
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# 2) Backend + bundled frontend
FROM python:3.11-slim
WORKDIR /app
COPY backend/pyproject.toml backend/README.md ./
COPY backend/app ./app
RUN pip install --no-cache-dir -e .
COPY backend/ ./
# place the built frontend where the API serves it
COPY --from=frontend /fe/dist ./app/platform/static

# Defaults; the host's env (e.g. Render's AI_PROVIDER=openai + OPENAI_API_KEY)
# overrides these at runtime.
ENV QDRANT_ENABLED=false NEO4J_ENABLED=false
EXPOSE 8000
# $PORT is provided by most hosts (Render/Railway); default to 8000 locally.
CMD ["sh", "-c", "uvicorn app.platform.api:app --host 0.0.0.0 --port ${PORT:-8000}"]
