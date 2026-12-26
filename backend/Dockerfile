FROM node:22-bookworm-slim AS console
WORKDIR /console
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/ ./
RUN pip install --no-cache-dir . && useradd --create-home dispatch
COPY --from=console /console/dist/index.html /app/index.html
ENV CONSOLE_PATH=/app/index.html PYTHONDONTWRITEBYTECODE=1
USER dispatch
CMD ["sh","-c","python -m seeds.load && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log"]
