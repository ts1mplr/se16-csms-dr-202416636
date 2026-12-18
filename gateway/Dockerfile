FROM python:3.12-slim
WORKDIR /gateway
RUN pip install --no-cache-dir fastapi uvicorn httpx python-multipart
COPY main.py .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8090"]
