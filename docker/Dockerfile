FROM python:3.11-slim

WORKDIR /app

COPY requirement.txt /app/requirement.txt
RUN pip install --no-cache-dir -r /app/requirement.txt

COPY server /app/server
COPY certs /app/certs

EXPOSE 5000

CMD ["python", "server/main.py", "--host", "0.0.0.0", "--port", "5000"]
