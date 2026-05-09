FROM python:3.10-slim

WORKDIR /app

RUN apt-get update && apt-get install -y libpq-dev gcc && rm -rf /var/lib/apt/lists/*
# Only need Flask for the web gateway
RUN pip install flask requests

ADD . .

EXPOSE 5000

CMD ["python", "app.py"]