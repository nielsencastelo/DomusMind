import hashlib
import secrets
import time

from django.core.management.base import BaseCommand, CommandError

from ponte import views
from ponte.models import Estado, Pedido

APARELHO = hashlib.sha256(b'simulador-domus').hexdigest()


class Command(BaseCommand):
    help = 'Faz uma pergunta no lugar da Alexa, para testar o caminho até o computador de casa.'

    def add_arguments(self, parser):
        parser.add_argument('pergunta')
        parser.add_argument('--camera', action='store_true')

    def handle(self, *args, **op):
        agora = time.time()
        if agora - views.estado().casa_vista > views.SEM_CASA:
            raise CommandError(views.DESLIGADO + ' Confira o agente.')
        Estado.objects.filter(pk=1).update(ativo_ate=agora + views.CONVERSA)
        p = Pedido.objects.create(request_id=secrets.token_hex(32), aparelho=APARELHO, criado=agora,
                                  acao='camera' if op['camera'] else 'ask', pergunta=op['pergunta'][:400])
        while time.time() - agora < 30:
            p.refresh_from_db()
            if p.resposta:
                self.stdout.write(p.resposta)
                self.stdout.write('(%.1f s; aparelho simulado %s)' % (time.time() - agora, APARELHO))
                return
            time.sleep(0.15)
        raise CommandError('Sem resposta em 30 segundos.')
