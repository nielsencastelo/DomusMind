"""Alexa falsa → site → agente → Studio → volta. Três processos reais; só câmera e modelo são simulados."""

import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import unittest

import apoio as a
import httpx

RAIZ = Path(__file__).resolve().parents[2]
STUDIO = os.environ['STUDIO_PYTHON']


def porta():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


class Completo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p1, p2 = porta(), porta()
        cls.site, cls.studio, cls.procs = f'http://127.0.0.1:{p1}', f'http://127.0.0.1:{p2}', []
        site = subprocess.Popen([sys.executable, '-B', 'site_process.py', str(p1)], cwd=Path(__file__).parent,
                                stdout=subprocess.PIPE, text=True)
        cls.procs.append(site)
        texto = ''
        while 'FIM' not in texto:
            linha = site.stdout.readline()
            assert linha, 'site não iniciou'
            texto += linha
        cls.k = a.serialization.load_pem_private_key(texto.split(' FIM')[0].encode(), None)
        cls.procs.append(subprocess.Popen([STUDIO, '-B', str(RAIZ / 'tests/ha/studio_process.py'), str(p2)]))
        for _ in range(100):
            try:
                httpx.get(cls.studio + '/control/reset')
                break
            except httpx.HTTPError:
                time.sleep(0.1)
        cls.agente = [STUDIO, '-B', str(RAIZ / 'studio/relay_agent.py')], dict(
            os.environ, RELAY_URL=cls.site, RELAY_TOKEN=a.TOKEN, BRIDGE_URL=cls.studio, VOICE_TOKEN='b' * 40)

    @classmethod
    def tearDownClass(cls):
        for p in cls.procs:
            p.terminate()
        for p in cls.procs:
            p.wait(10)
        cls.procs[0].stdout.close()

    def dizer(self, *args, **k):
        corpo = a.fala(*args, **k)
        start = time.monotonic()
        r = httpx.post(self.site + '/alexa/', content=corpo, headers=a.cabecalhos(corpo, k=self.k), timeout=10)
        self.assertEqual(r.status_code, 200)
        self.ms = (time.monotonic() - start) * 1000
        return r.json()['response']['outputSpeech']['text']

    def test_whole_path(self):
        self.assertIn('não foi autorizado', self.dizer(tipo='LaunchRequest'))
        httpx.get(self.site + '/teste/autorizar/')
        self.assertIn('desligado', self.dizer(tipo='LaunchRequest'))
        self.procs.append(subprocess.Popen(self.agente[0], env=self.agente[1]))
        for _ in range(50):
            if 'pronto' in self.dizer(tipo='LaunchRequest'):
                break
            time.sleep(0.1)
        time.sleep(3)  # o agente ainda pode estar na espera longa
        tempos = []
        for _ in range(10):
            self.assertEqual(self.dizer('PerguntaIntent', 'quanto é sete vezes oito'), 'Vejo uma caixa.')
            tempos.append(self.ms)
        print('ida e volta local: mediana %.0f ms, máximo %.0f ms' % (sorted(tempos)[5], max(tempos)))
        self.assertLess(max(tempos), 4000)
        self.assertEqual(self.dizer('CameraPerguntaIntent', 'há uma caixa'), 'Vejo uma caixa.')
        httpx.get(self.studio + '/control/slow/4.5')
        self.assertIn('processando', self.dizer('EntradaIntent'))
        self.assertLess(self.ms, 7000)
        time.sleep(2.5)
        self.assertIn('Vejo uma caixa.', self.dizer('ResultadoIntent'))
        self.assertIn('não autorizou', self.dizer_outro())

    def dizer_outro(self):
        """Autorizado no site, mas revogado na ponte: a decisão final é do Studio."""
        httpx.get(self.studio + '/control/off')
        return self.dizer('PerguntaIntent', 'oi')


if __name__ == '__main__':
    unittest.main()
