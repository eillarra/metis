FROM node:22-alpine AS develop-stage
WORKDIR /app
COPY package*.json ./
RUN yarn global add vite
COPY . .

FROM develop-stage AS build-stage
RUN yarn
RUN yarn build

FROM python:3.13.9-slim AS production-stage

EXPOSE 5000

RUN apt-get update && \
  apt-get install -y build-essential default-libmysqlclient-dev pkg-config weasyprint && \
  rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

WORKDIR /app

COPY uv.lock pyproject.toml /app/
RUN uv sync --locked --no-install-project --no-dev

COPY . /app
RUN uv sync --locked --no-dev

ENV PATH="/app/.venv/bin:$PATH"
COPY --from=build-stage /app/vue/dist /app/vue/dist
