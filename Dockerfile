FROM python:3.9-slim-buster

WORKDIR /var/www/asgard/backend

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev python3-dev \
    libcurl4-openssl-dev libssl-dev

COPY . .

RUN pip install --no-cache-dir -r requirements.txt