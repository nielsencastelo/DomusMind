"""Entrada do contêiner. Na KingHost a entrada é o domus.wsgi."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'domus_site.settings')
application = get_wsgi_application()
