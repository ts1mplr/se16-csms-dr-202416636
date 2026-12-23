FROM python:3.12-slim
WORKDIR /gateway
RUN pip install --no-cache-dir fastapi==0.168.4 uvicorn==0.58.0 httpx==0.29.0 python-multipart==0.0.37
COPY main.py .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8090"]
