FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --system --uid 10001 lab
USER lab
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
