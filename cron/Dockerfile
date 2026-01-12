# AlphaNatt Terminal - Daily Update Cron Job
# Runs at 00:01 UTC daily to update:
#   1. EMRS backtest results
#   2. Composite Fair Value model data

FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all Python scripts and data files
COPY *.py .
COPY *.csv .

# Set environment variables (set actual values in Railway)
ENV GITHUB_TOKEN=""
ENV GITHUB_REPO="nasserwahbeh/alphanatt-terminal"

# Default script (override with RUN_SCRIPT env var for breadth service)
ENV RUN_SCRIPT="run_all_updates.py"
CMD python ${RUN_SCRIPT}
