# Candor — one container: FastAPI app + Node (snarkjs) for zero-knowledge proofs.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY zk/package.json zk/package-lock.json zk/
RUN cd zk && npm ci --omit=dev --no-audit --no-fund
COPY . .
ENV CANDOR_DATA=/app/data PORT=8000 CANDOR_SEED_ASYNC=1 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["sh", "-c", "uvicorn server.app:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
