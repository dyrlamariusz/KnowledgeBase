FROM python:3.10-slim

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Dependency manifest
COPY requirements.txt .

# Python dependencies
# CPU-only PyTorch first (the default PyPI wheel bundles several GB of CUDA libraries)
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple \
 && pip install --no-cache-dir -r requirements.txt

# spaCy model used by FactExtractor; without it the extractor falls back to heuristics
RUN python -m spacy download en_core_web_sm || true

# Application code
COPY . .

# Port
EXPOSE 8000

# Start the API
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
