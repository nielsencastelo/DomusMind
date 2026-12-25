"""Site da KingHost: assinatura da Amazon, autorização, fila e senha do computador de casa."""

import datetime
import io
import json
from pathlib import Path
import threading
import time
import unittest

import apoio as a
from django.core.management import CommandError, call_command
from django.db import connection
from django.test import Client
from ponte import assinatura, views
from ponte.models import Aparelho, Estado, Pedido

call_command('migrate', verbosity=0)
a.confiar()
CASA = {'X-Domus-Token': a.TOKEN}


def http(h):
    return {'HTTP_' + k.upper().replace('-', '_'): v for k, v in h.items()}


class Base(unittest.TestCase):
    def setUp(self):
        for m in (Pedido, Aparelho, Estado):
            m.objects.all().delete()
        assinatura._certificados.clear()
        views.ESPERA = 0.4
        self.c = Client()

    def enviar(self, corpo, h=None):
        return Client().post('/alexa/', corpo, content_type='application/json', **http(h or a.cabecalhos(corpo)))

    def dizer(self, *args, **k):
        r = self.enviar(a.fala(*args, **k))
        self.assertEqual(r.status_code, 200)
        return r.json()['response']['outputSpeech']['text']

    def casa(self, rota, corpo=None, h=CASA):
        return Client().post('/casa/%s/' % rota, json.dumps(corpo or {}), content_type='application/json', **http(h))

    def autorizar(self):
        self.dizer(tipo='LaunchRequest')
        Aparelho.objects.update(autorizado=True)
        self.casa('buscar')


class Assinatura(Base):
    def test_only_amazon_address(self):
        bons = ('https://s3.amazonaws.com/echo.api/x.pem', 'https://S3.amazonaws.com:443/echo.api/x.pem',
                'https://s3.amazonaws.com/echo.api/../echo.api/x.pem')
        for u in bons:
            self.assertEqual(assinatura.endereco(u), 'https://s3.amazonaws.com/echo.api/x.pem')
        for u in ('http://s3.amazonaws.com/echo.api/x', 'https://evil.com/echo.api/x', 'https://s3.amazonaws.com/EcHo.aPi/x',
                  'https://s3.amazonaws.com/echo.api/../bucket/x', 'https://s3.amazonaws.com:563/echo.api/x',
                  'https://s3.amazonaws.com@evil.com/echo.api/x', 'https://s3.amazonaws.com/echo.api/%2e%2e/b/x', '',
                  'https://s3.amazonaws.com:x/echo.api/x'):
            with self.assertRaises(assinatura.Invalida, msg=u):
                assinatura.endereco(u)

    def test_forged_requests(self):
        corpo = a.fala('PerguntaIntent', 'oi')
        h = a.cabecalhos(corpo)
        for corpo2, h2 in ((corpo + b' ', h), (corpo, a.cabecalhos(corpo, k=a.K_MEIO)), (corpo, {}),
                           (corpo, dict(h, **{'Signature-256': '###'}))):
            self.assertEqual(self.enviar(corpo2, h2 or {'X': ''}).status_code, 400)
        self.assertFalse(Aparelho.objects.exists())

    def test_old_or_other_skill(self):
        velho = a.AGORA - datetime.timedelta(minutes=10)
        for corpo in (a.fala(tipo='LaunchRequest', quando=velho), a.fala(tipo='LaunchRequest', skill='amzn1.ask.skill.x'),
                      b'{}', b'[]', b'nada'):
            self.assertEqual(self.enviar(corpo).status_code, 400)

    def test_bad_chains(self):
        k = a.chave()
        c, D = a.certificado, assinatura.DOMINIO
        vencido = dict(de=a.AGORA - 3 * a.DIA, ate=a.AGORA - a.DIA)
        ruins = {
            'outro domínio': c('F', k, 'Meio', a.K_MEIO, dominio='evil.com') + a.MEIO,
            'vencido': c('F', k, 'Meio', a.K_MEIO, dominio=D, **vencido) + a.MEIO,
            'sem intermediária': a.FOLHA,
            'raiz desconhecida': c('F', k, 'X', k, dominio=D) + c('X', k, 'X', k, ca=True),
            'nome igual, chave falsa': c('F', k, 'Raiz', k, dominio=D),
            'intermediária não é CA': c('F', k, 'M2', k, dominio=D) + c('M2', k, 'Raiz', a.K_RAIZ),
            'limite de cadeia': c('F', k, 'M3', k, dominio=D) + c('M3', k, 'M2', a.K_MEIO, ca=True)
                                + c('M2', a.K_MEIO, 'Raiz', a.K_RAIZ, ca=True, limite=0),
            'vazio': b'', 'lixo': b'-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n',
        }
        for nome, dados in ruins.items():
            with self.assertRaises(assinatura.Invalida, msg=nome):
                assinatura.conferir_cadeia(assinatura.ler(dados), a.AGORA)

    def test_real_amazon_chain(self):
        """Certificado público da Amazon, de 2023, contra as raízes reais do certifi."""
        reais = {}
        with open(assinatura.certifi.where(), 'rb') as f:
            for c in assinatura.ler(f.read()):
                reais.setdefault(c.subject.sha256, []).append(c)
        certs = assinatura.ler((Path(__file__).parent / 'amazon-2023.pem').read_bytes())
        teste, assinatura.raizes = assinatura.raizes, lambda: reais
        try:
            em = lambda ano: datetime.datetime(ano, 6, 1, tzinfo=datetime.timezone.utc)
            assinatura.conferir_cadeia(certs, em(2023))
            with self.assertRaises(assinatura.Invalida):
                assinatura.conferir_cadeia(certs, em(2024))
        finally:
            assinatura.raizes = teste


class Conversa(Base):
    def test_device_needs_approval(self):
        self.assertIn('não foi autorizado', self.dizer(tipo='LaunchRequest'))
        codigo = Aparelho.objects.get().codigo
        self.casa('buscar')
        call_command('aparelhos', autorizar=codigo, stdout=io.StringIO())
        self.assertIn('Domus pronto', self.dizer(tipo='LaunchRequest'))
        call_command('aparelhos', remover=codigo, stdout=io.StringIO())
        self.assertIn('não foi autorizado', self.dizer('PerguntaIntent', 'oi'))
        self.assertFalse(Pedido.objects.exists())

    def test_question_goes_once_and_returns(self):
        self.autorizar()
        views.ESPERA = 3
        corpo, falas = a.fala('PerguntaIntent', 'quanto é dois mais dois'), []

        def alexa():
            falas.append(self.enviar(corpo).json()['response']['outputSpeech']['text'])
            connection.close()

        ts = [threading.Thread(target=alexa) for _ in range(2)]  # a Amazon pode repetir
        for t in ts:
            t.start()
        pedidos = []
        for _ in range(40):
            pedidos += self.casa('buscar').json()['pedidos']
            time.sleep(0.02)
        self.assertEqual(len(pedidos), 1)
        self.assertEqual((pedidos[0]['action'], pedidos[0]['question']), ('ask', 'quanto é dois mais dois'))
        self.casa('responder', dict(request_id=pedidos[0]['request_id'], speech='Quatro.'))
        for t in ts:
            t.join()
        self.assertEqual(falas, ['Quatro.'] * 2)

    def test_slow_offline_and_cleanup(self):
        self.autorizar()
        self.assertEqual(self.dizer('CameraPerguntaIntent', 'há alguém'), views.DEMORA)
        Pedido.objects.update(criado=time.time() - 300)
        Estado.objects.update(casa_vista=time.time() - 60)
        self.assertEqual(self.dizer('PerguntaIntent', 'oi'), views.DESLIGADO)
        self.assertFalse(Pedido.objects.exists())

    def test_simulated_question(self):
        saida = io.StringIO()
        with self.assertRaises(CommandError):
            call_command('simular', 'oi', stdout=saida)  # computador desligado
        self.casa('buscar')
        t = threading.Thread(target=lambda: (call_command('simular', 'oi', camera=True, stdout=saida), connection.close()))
        t.start()
        for _ in range(50):
            pedidos = self.casa('buscar').json()['pedidos']
            if pedidos:
                break
            time.sleep(0.05)
        self.assertEqual((pedidos[0]['action'], pedidos[0]['question']), ('camera', 'oi'))
        self.casa('responder', {'request_id': pedidos[0]['request_id'], 'speech': 'tudo certo'})
        t.join(5)
        self.assertIn('tudo certo', saida.getvalue())

    def test_old_question_is_not_delivered(self):
        self.autorizar()
        self.dizer('PerguntaIntent', 'oi')
        Pedido.objects.update(criado=time.time() - 30)
        self.assertEqual(self.casa('buscar').json()['pedidos'], [])

    def test_home_password(self):
        for h in ({}, {'X-Domus-Token': 'x' * 64}):
            self.assertEqual(self.casa('buscar', h=h).status_code, 403)
            self.assertEqual(self.casa('responder', h=h).status_code, 403)
        self.assertEqual(self.casa('responder', dict(request_id='x')).status_code, 400)
        self.assertEqual(self.c.get('/casa/buscar/').status_code, 405)

    def test_poll_speed(self):
        self.assertEqual(self.casa('buscar').json()['espera'], views.LENTO)
        self.autorizar()
        self.dizer(tipo='LaunchRequest')
        self.assertEqual(self.casa('buscar').json()['espera'], views.RAPIDO)

    def test_public_page_tells_nothing(self):
        self.assertEqual(self.c.get('/').content, b'Domus no ar.')


if __name__ == '__main__':
    unittest.main()
