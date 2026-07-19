# Open Roots core API. Build context = repository root.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN useradd --create-home --uid 1000 openroots
WORKDIR /app

COPY packages/module-sdk packages/module-sdk
COPY apps/api apps/api
RUN pip install ./packages/module-sdk ./apps/api

USER openroots
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=5 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

CMD ["uvicorn", "--factory", "openroots_api.main:create_app", "--host", "0.0.0.0", "--port", "8000"]
