import re
import time

from django.core.management.base import BaseCommand, CommandError

from ponte.models import Aparelho


class Command(BaseCommand):
    help = 'Lista os Echos que falaram com a skill e autoriza ou remove um deles.'

    def add_arguments(self, parser):
        grupo = parser.add_mutually_exclusive_group()
        grupo.add_argument('--autorizar', metavar='CODIGO')
        grupo.add_argument('--remover', metavar='CODIGO')

    def handle(self, *args, **op):
        codigo = op['autorizar'] or op['remover']
        if codigo:
            if not re.match(r'^[a-f0-9]{64}$', codigo):
                raise CommandError('O código tem 64 caracteres. Copie-o da lista.')
            if not Aparelho.objects.filter(codigo=codigo).update(autorizado=bool(op['autorizar'])):
                raise CommandError('Aparelho não encontrado. Abra a skill nele primeiro.')
        for a in Aparelho.objects.order_by('-visto')[:20]:
            quando = time.strftime('%d/%m/%Y %H:%M', time.localtime(a.visto))
            self.stdout.write('%s  %s  %s' % (a.codigo, 'autorizado' if a.autorizado else 'PENDENTE  ', quando))
        if not Aparelho.objects.exists():
            self.stdout.write('Nenhum aparelho falou com a skill ainda.')
