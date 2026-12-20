FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY index.html .
COPY *.png .

EXPOSE 10000
ENV PORT=10000

CMD ["python", "app.py"]
