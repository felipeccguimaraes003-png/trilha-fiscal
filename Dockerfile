# Trilha Fiscal: API (FastAPI) servindo a interface React já construída.

# 1) Interface
FROM node:22-alpine AS interface
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

# 2) API
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    TRILHA_DADOS=/app/dados TRILHA_INTERFACE=/app/interface \
    TRILHA_OFICIAL_URL=http://calculadora-oficial:8080/api/calculadora
WORKDIR /app
COPY api/pyproject.toml ./api/
COPY api/src ./api/src
RUN pip install --no-cache-dir ./api
COPY dados ./dados
COPY --from=interface /web/dist ./interface
RUN useradd --create-home trilha
USER trilha
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --retries=6 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/saude', timeout=2)"
CMD ["uvicorn", "trilha_fiscal.web.principal:criar", "--factory", "--host", "0.0.0.0", "--port", "8080"]
