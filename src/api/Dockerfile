FROM python:3.13-alpine3.25
RUN apk upgrade --no-cache
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN adduser -S -u 10001 lab
USER lab
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
