FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . /app
EXPOSE 5000
# Set sane defaults for env (can be overridden)
ENV PAYMENT_TOKEN="" INTERNAL_AUTH="" ALLOWED_NOTIFY_HOSTS=127.0.0.1,localhost
CMD ["python", "input.py"]
