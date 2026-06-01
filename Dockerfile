FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    OUTPUT_DIR=/app/output \
    DATA_DIR=/data

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app /app/app
COPY app/main.py /app/main.py
COPY tests /workspace/tests
COPY .env.example /app/.env.example

RUN mkdir -p /app/output /data

CMD ["python", "/app/main.py", "--urls", "/data/urls.txt"]
