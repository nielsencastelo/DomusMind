FROM python:3.11-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DM_HOME=/data
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && useradd -u 10001 -m studio && mkdir /data && chown studio /data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py ./
COPY test_studio.py ./
COPY integrations/lambda_function.py integrations/lambda_function.py
COPY web web
USER studio
CMD ["python","server.py"]
