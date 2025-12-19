FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    zip \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY input.py .
COPY input_backup.py .

# Create logs directory
RUN mkdir -p logs config

# Set environment variables
ENV FLASK_APP=input.py
ENV FLASK_DEBUG=False
ENV PAYMENT_TOKEN=test_token_secured_via_env
ENV MAIL_SERVER_KEY=test_mail_key_secured_via_env
ENV INTERNAL_AUTH=test_auth_secured_via_env

# Expose port
EXPOSE 5000

# Run the application
CMD ["python", "input.py"]
