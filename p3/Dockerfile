FROM python:3.14-slim

WORKDIR /code
ENV PYTHONPATH=/code/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    g++ git \
    && rm -rf /var/lib/apt/lists/*

COPY p3/requirements.txt /code/requirements.txt

RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

COPY p1 /code/app/p1
COPY p2 /code/app/p2
COPY p3 /code/app/p3

CMD ["uvicorn", "p3.src.main:app", "--host", "0.0.0.0", "--port", "80"]
