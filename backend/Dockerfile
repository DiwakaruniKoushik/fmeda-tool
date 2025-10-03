# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies including Tk libraries for spicelib
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    tk \
    python3-tk \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create data directories
RUN mkdir -p /app/data/uploads /app/data/results

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]