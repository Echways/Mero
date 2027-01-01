FROM python:3.15.2-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv==0.13.5 && uv sync --locked --no-dev --no-cache
COPY src/ src/
COPY deploy/scripts/ scripts/
RUN mkdir -p src/media src/staticfiles && chown www-data:www-data src/media src/staticfiles
USER www-data
WORKDIR /app/src
CMD ["sh", "/app/scripts/entrypoint.sh"]
