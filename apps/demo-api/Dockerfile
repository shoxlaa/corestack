FROM python:3.14.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app/ app/

# Run as an unprivileged user (nobody).
USER 65534:65534

EXPOSE 8000

# uvicorn is PID 1 and handles SIGTERM itself: it stops accepting new
# connections and finishes in-flight requests, so pods terminate quickly
# instead of waiting for the 30 s grace period.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-graceful-shutdown", "10"]
