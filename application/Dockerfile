FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m -u 10001 extractor
COPY app.py engine.py accounts.py accounting.py ./
COPY static ./static
COPY exemples ./exemples
RUN mkdir -p /app/data && chown extractor:extractor /app/data
ENV BANKEXTRACT_DATA=/app/data
USER extractor
EXPOSE 8000
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000","--no-access-log"]
