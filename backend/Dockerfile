FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_URL=sqlite:////app/data/casa_essenza.db \
    UPLOAD_DIR=/app/uploads

# Usuário sem privilégios: a API não precisa de root para rodar.
RUN useradd --create-home --uid 1000 appuser

WORKDIR /app

# Dependências de execução apenas: pytest e HTTPX ficam fora da imagem.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Migrações e seed entram na imagem para rodar dentro do contêiner.
COPY app ./app
COPY migrations ./migrations
COPY scripts ./scripts
COPY alembic.ini ./alembic.ini

# Banco e fotos ficam em pastas graváveis, que o compose monta como volumes.
RUN mkdir -p /app/data /app/uploads && chown -R appuser:appuser /app/data /app/uploads

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
