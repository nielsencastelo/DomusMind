import os, sys

# Mesmo padrão dos outros sistemas em /home/nazaap/apps_wsgi.
BASE = '/home/nazaap/apps_wsgi'

activate_this = BASE + '/env_domus/bin/activate_this.py'
with open(activate_this) as file_:
    exec(file_.read(), dict(__file__=activate_this))

sys.path.insert(0, BASE + '/domus')

os.environ['PYTHON_EGG_CACHE'] = BASE + '/.python-eggs'
os.environ['DJANGO_SETTINGS_MODULE'] = 'domus_site.settings'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
