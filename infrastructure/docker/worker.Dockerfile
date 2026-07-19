# Open Roots background worker. Build context = repository root.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN useradd --create-home --uid 1000 openroots
WORKDIR /app

COPY packages/module-sdk packages/module-sdk
COPY apps/worker apps/worker
RUN pip install ./packages/module-sdk ./apps/worker

USER openroots

# A queue-aware health signal arrives with the job executor (Phase 4);
# until then container liveness = process liveness.
CMD ["python", "-m", "openroots_worker.main"]
