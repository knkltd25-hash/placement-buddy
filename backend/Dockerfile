FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Create data directory
RUN mkdir -p /app/data

# Use environment variable for port
ENV BACKEND_PORT=8000
EXPOSE ${BACKEND_PORT}

CMD sh -c "uvicorn main:app --host 0.0.0.0 --port ${BACKEND_PORT}"
