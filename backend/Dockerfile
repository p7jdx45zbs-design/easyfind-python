FROM python:3.11-slim

WORKDIR /app
COPY ./app /app/app
COPY requirements.txt /app/

RUN apt-get update && apt-get install -y build-essential libpq-dev \
 && pip install --no-cache-dir -r requirements.txt \
 && apt-get remove -y build-essential \
 && apt-get autoremove -y \
 && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
