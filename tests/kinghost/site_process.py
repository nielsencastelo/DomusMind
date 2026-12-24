"""Site de teste em um soquete, com a Amazon falsa. Imprime pedidos assinados sob demanda."""

import sys
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer

import apoio as a
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application

call_command('migrate', verbosity=0)
a.confiar()
from ponte.models import Aparelho

app = get_wsgi_application()


def wsgi(environ, start):
    if environ['PATH_INFO'] == '/teste/autorizar/':
        Aparelho.objects.update(autorizado=True)
        start('200 OK', [])
        return [b'']
    return app(environ, start)


class Servidor(ThreadingMixIn, WSGIServer):
    daemon_threads = True


class Mudo(WSGIRequestHandler):
    def log_message(self, *args):
        pass


s = Servidor(('127.0.0.1', int(sys.argv[1])), Mudo)
s.set_app(wsgi)
print(a.K_FOLHA.private_bytes(a.serialization.Encoding.PEM, a.serialization.PrivateFormat.PKCS8,
                              a.serialization.NoEncryption()).decode(), 'FIM', flush=True)
s.serve_forever()
