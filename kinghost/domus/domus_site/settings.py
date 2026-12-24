"""Ponte entre a Alexa e o computador de casa. Sem login, painel, imagens ou arquivos públicos."""

from pathlib import Path

from decouple import Csv, config
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = False
SECRET_KEY = config('DOMUS_SECRET_KEY')
SKILL_ID = config('DOMUS_SKILL_ID')
RELAY_TOKEN = config('DOMUS_RELAY_TOKEN')
ALLOWED_HOSTS = config('DOMUS_HOSTS', default='nazaap.com,www.nazaap.com', cast=Csv())

if len(RELAY_TOKEN) < 32 or not SKILL_ID.startswith('amzn1.ask.skill.'):
    raise ImproperlyConfigured('Revise DOMUS_RELAY_TOKEN e DOMUS_SKILL_ID no .env.')

INSTALLED_APPS = ['ponte']
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.common.CommonMiddleware',  # recusa endereços fora de DOMUS_HOSTS
]
ROOT_URLCONF = 'domus_site.urls'

# Banco próprio e pequeno: não toca nos bancos dos outros sistemas.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': str(BASE_DIR / 'dados' / 'domus.sqlite3'),
        'OPTIONS': {'timeout': 5},
    }
}
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LANGUAGE_CODE = 'pt-br'
TIME_ZONE = 'America/Sao_Paulo'
USE_TZ = True

DATA_UPLOAD_MAX_MEMORY_SIZE = 65536
