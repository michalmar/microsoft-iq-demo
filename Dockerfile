FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

RUN groupadd --system appgroup && useradd --system --gid appgroup --create-home appuser

RUN pip install --no-cache-dir "azure-identity>=1.19,<2.0"

COPY pyproject.toml /app/pyproject.toml
COPY src/miq_demo /app/src/miq_demo

RUN pip install --no-cache-dir --no-deps .

USER appuser

EXPOSE 8000

CMD ["python", "-m", "miq_demo.webapp.server"]
