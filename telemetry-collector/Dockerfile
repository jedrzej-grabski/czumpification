FROM python:3.12-slim

WORKDIR /app

# Install smartmontools for SMART data collection
RUN apt-get update && apt-get install -y \
    smartmontools \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Run as non-root user (but needs access to disks for SMART)
# In production, you may need to run with --privileged or specific capabilities

CMD ["python", "main.py", "--daemon"]
