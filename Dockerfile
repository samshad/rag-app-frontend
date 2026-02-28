# ── Multi-stage build for production Streamlit app ────────────────────
# Stage 1: install Python deps in an isolated builder
# Stage 2: minimal runtime image — non-root, healthcheck, lean

# ── Stage 1: Builder ──────────────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir --prefix=/install -r requirements.txt

# ── Stage 2: Runtime ──────────────────────────────────────────────────
FROM python:3.11-slim

LABEL maintainer="rag-chat-team" \
      version="1.0.0" \
      description="Streamlit frontend for FastAPI-Ollama RAG system"

WORKDIR /app

# Install curl for healthcheck — single layer, clean up immediately
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user (CIS Docker Benchmark §4.1)
RUN useradd --create-home --no-log-init --uid 1000 appuser

# Copy only installed packages from builder
COPY --from=builder /install /usr/local

# Copy application source (respects .dockerignore)
COPY --chown=appuser:appuser . .

# Runtime environment
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fs http://localhost:8501/_stcore/health || exit 1

CMD ["streamlit", "run", "app.py", \
     "--server.fileWatcherType=none", \
     "--server.runOnSave=false", \
     "--client.toolbarMode=minimal"]
