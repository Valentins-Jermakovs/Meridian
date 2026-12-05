FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd --system app \
    && useradd --system \
        --gid app \
        --home-dir /home/app \
        --shell /usr/sbin/nologin \
        app

COPY app/ .

RUN chmod -R a+rX /app

EXPOSE 8000

USER app

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]