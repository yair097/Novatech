FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home \
       --home-dir /nonexistent --shell /usr/sbin/nologin app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY manage.py .
COPY config ./config
COPY accounts ./accounts
COPY incidents ./incidents
COPY audit ./audit

RUN mkdir -p /app/data \
    && chown app:app /app/data \
    && chmod 0750 /app/data

USER app

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py seed_lab && exec python manage.py runserver 0.0.0.0:8000 --noreload"]
