# EMRS Daily Update Cron Job
# Runs at 00:01 UTC daily to update EMRS backtest results

FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the update script
COPY daily_update_emrs.py .
COPY backtest_results.csv .

# Set environment variable for GitHub token (set in Railway)
ENV GITHUB_TOKEN=""
ENV GITHUB_REPO="nasser-wahbeh/alphanatt-terminal"

# Run the update script
CMD ["python", "daily_update_emrs.py"]
