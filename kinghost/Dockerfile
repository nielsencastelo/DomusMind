FROM python:3.12-slim
WORKDIR /site
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY domus/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt "gunicorn>=23,<24" \
 && useradd -u 10002 -m domus
COPY domus/ .
RUN mkdir -p dados && chown domus dados
USER domus
# Cada fala da Alexa ocupa uma thread por até 5,5 s.
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn domus_site.wsgi_docker:application -b 0.0.0.0:8000 --workers 1 --threads 16 --timeout 30"]
