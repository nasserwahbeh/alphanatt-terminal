# Backend Dockerfile for Railway deployment
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Railway sets PORT env variable - default to 8000 for local
ENV PORT=8000

# Expose port
EXPOSE $PORT

# Run the application using PORT env variable
CMD uvicorn main:app --host 0.0.0.0 --port $PORT
