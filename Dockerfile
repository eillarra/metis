# Stage 1: Python dependency builder
FROM python:3.13-slim AS python-builder

RUN apt-get update && \
  apt-get install -y build-essential default-libmysqlclient-dev pkg-config && \
  rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

COPY uv.lock pyproject.toml /app/
RUN uv export --no-dev --no-emit-project > requirements.txt && \
    uv pip install --system --no-cache -r requirements.txt

# Stage 2: Node.js development base
FROM node:22-alpine AS node-deps

WORKDIR /app
COPY package*.json ./
RUN yarn global add vite
COPY . .

# Stage 3: Build frontend assets
FROM node-deps AS node-builder

RUN yarn
RUN yarn build

# Stage 4: Production image
FROM python:3.13-slim AS production

EXPOSE 5000

RUN apt-get update && \
  apt-get install -y --no-install-recommends default-libmysqlclient-dev weasyprint && \
  rm -rf /var/lib/apt/lists/*

COPY --from=python-builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=python-builder /usr/local/bin /usr/local/bin
COPY --from=node-builder /app/vue/dist /app/vue/dist

COPY . /app

WORKDIR /app
