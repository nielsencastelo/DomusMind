FROM python:3.11-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DM_HOME=/data
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && useradd -u 10001 -m studio && mkdir /data && chown studio /data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Modelos de rosto e de voz: baixados só na construção, com SHA-256 conferido. Em uso, nada é baixado.
ENV DM_FACES=/srv/.modelos
COPY faces.py speakers.py people.py meaning.py store.py models.py ./
RUN python faces.py && python speakers.py && python people.py && python meaning.py
# Voz local opcional: DM_LOCAL_VOICE=1 em studio/.env, e reconstrua a imagem.
ARG LOCAL_VOICE=0
COPY requirements-local.txt local_voice.py ./
RUN if [ "$LOCAL_VOICE" = 1 ]; then pip install --no-cache-dir -r requirements-local.txt && python local_voice.py; fi
COPY *.py ./
COPY integrations/lambda_function.py integrations/pt-BR.json integrations/
COPY web web
USER studio
CMD ["python","server.py"]
