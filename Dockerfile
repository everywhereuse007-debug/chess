FROM python:3.12-slim AS unpack
WORKDIR /source
COPY chess-source.zip /tmp/chess-source.zip
RUN python -m zipfile -e /tmp/chess-source.zip /source
FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY --from=unpack /source/frontend/ ./
RUN npm ci
RUN npm run build
FROM python:3.12-slim-bookworm
WORKDIR /app/backend
RUN apt-get update && apt-get install -y --no-install-recommends stockfish && rm -rf /var/lib/apt/lists/*
COPY --from=unpack /source/backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=unpack /source/backend/ ./
COPY --from=frontend /build/dist /app/frontend/dist
ENV STOCKFISH_PATH=/usr/games/stockfish DATABASE_PATH=/var/data/chess.sqlite3 PORT=10000
EXPOSE 10000
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-10000}"]
