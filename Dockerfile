FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY adsb_pq ./adsb_pq
COPY backend ./backend
COPY results ./results
ENV ADSB_RESULTS_DIR=/app/results DJANGO_DB_PATH=/data/db.sqlite3
WORKDIR /app/backend
EXPOSE 8000
CMD ["sh", "-c", "mkdir -p /data && python manage.py migrate --noinput && gunicorn config.wsgi:application -b 0.0.0.0:${PORT:-8000}"]
