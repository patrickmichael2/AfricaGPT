FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY logo.png .

EXPOSE 10000
ENV PORT=10000
ENV GRADIO_SERVER_NAME="0.0.0.0"

CMD ["python", "app.py"]
