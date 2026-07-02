# ── Stage 1: builder ─────────────────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /app

# System deps needed to compile psycopg2 / PyMuPDF bindings
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Step 1: install torch CPU-only from PyTorch's CPU wheel index.
#         This avoids pulling ~2.5 GB of NVIDIA/CUDA wheels that are
#         useless on Fargate / EC2 free-tier (no GPU).
RUN pip install --no-cache-dir --prefix=/install \
        torch==2.10.0 \
        --index-url https://download.pytorch.org/whl/cpu

# Step 2: install remaining requirements.
#         pip sees torch is already satisfied and skips it,
#         so no CUDA wheels are pulled.
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ── Stage 2: runtime ─────────────────────────────────────────────────────
FROM python:3.11-slim AS runtime

WORKDIR /app

# Only the shared libs needed at runtime (not build tools)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder stage
COPY --from=builder /install /usr/local

# Copy application source only (finalized_data, .dvc, frontend excluded via .dockerignore)
COPY src/ ./src/

# PYTHONPATH so bare imports like `from api.main` resolve under /app/src
ENV PYTHONPATH=/app/src
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

# Non-root user for security best practice
RUN useradd -m -u 1000 appuser && chown -R appuser /app
USER appuser

# 1 worker on free-tier (t2.micro = 1 vCPU / 1 GB RAM).
# Increase to 2 on t3.small or larger.
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
