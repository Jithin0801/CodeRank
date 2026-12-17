# Dev image: runs CodeRank v1 as it was in 2021 (Python 3.7, Django 3.1).
FROM python:3.7-slim

# No .pyc files (the bind mount would write them into the repo); unbuffered logs.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# psycopg2 2.8.6 has no arm64 wheel, so it is compiled here:
# gcc (compiler), libc6-dev (C headers, skipped by --no-install-recommends),
# libpq-dev (Postgres client library and pg_config).
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Requirements first, so code changes don't invalidate the pip layer cache.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
