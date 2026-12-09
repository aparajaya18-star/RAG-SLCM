FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist ./static
ENV DATA_DIR=/data
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.web:server --host 0.0.0.0 --port ${PORT:-8000}"]