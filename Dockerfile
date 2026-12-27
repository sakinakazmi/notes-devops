FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py RESPONSE_DELAY ./
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--preload", "--workers", "2", "--threads", "4", "app:app"]
