FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

COPY rest-adapter/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY rest-adapter/app.py ./app.py
COPY mock-data ./mock-data

EXPOSE 8080

CMD ["ddtrace-run", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
