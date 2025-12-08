# Use lightweight Python base image
FROM python:3.10-slim

# Set working directory in container
WORKDIR /app

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt

# Copy the entire backend application
COPY backend/ ./backend/
COPY search_fetch/ ./search_fetch/
COPY ingestion/ ./ingestion/
COPY embedding/ ./embedding/
COPY indexer/ ./indexer/
COPY cache/ ./cache/
COPY retriever/ ./retriever/
COPY llm_interface/ ./llm_interface/

# Create storage directory for database and other persistent data
RUN mkdir -p /app/database && \
    mkdir -p /app/storage/vector_store && \
    mkdir -p /app/storage/metadata && \
    mkdir -p /app/storage/archive

# Expose the port (default 8000)
EXPOSE 8000

# Health check to ensure container is healthy
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Start the backend with Uvicorn
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
