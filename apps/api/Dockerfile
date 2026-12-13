FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY apps/api /srv/apps/api
COPY configs /srv/configs
RUN pip install --no-cache-dir -e "/srv/apps/api" psycopg[binary] pytesseract
WORKDIR /srv/apps/api
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
