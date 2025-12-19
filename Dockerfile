FROM python:3.11-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir -r requirements.txt
# Example environment variables should be provided at runtime
CMD ["./run_test.sh", "input.py"]
