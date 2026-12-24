"""Amazon falsa: cadeia de certificados própria e pedidos assinados. Nada sai da máquina."""

import base64
import datetime
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid

SITE = Path(__file__).resolve().parents[2] / 'kinghost' / 'domus'
sys.path.insert(0, str(SITE))
SKILL, TOKEN = 'amzn1.ask.skill.teste', 'r' * 64
os.environ.update(DJANGO_SETTINGS_MODULE='domus_site.settings', DOMUS_SECRET_KEY='s' * 50,
                  DOMUS_SKILL_ID=SKILL, DOMUS_RELAY_TOKEN=TOKEN, DOMUS_HOSTS='testserver,127.0.0.1')

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID
import django
from django.conf import settings

pasta = tempfile.TemporaryDirectory()
settings.DATABASES['default']['NAME'] = os.path.join(pasta.name, 'teste.sqlite3')
django.setup()

from ponte import assinatura

URL = 'https://s3.amazonaws.com/echo.api/echo-api-cert-teste.pem'
AGORA = datetime.datetime.now(datetime.timezone.utc)
DIA = datetime.timedelta(days=1)


def chave():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def certificado(nome, k, emissor, k_emissor, ca=False, dominio=None, de=AGORA - DIA, ate=AGORA + DIA, limite=None):
    n = lambda t: x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, t)])
    b = (x509.CertificateBuilder().subject_name(n(nome)).issuer_name(n(emissor)).public_key(k.public_key())
         .serial_number(x509.random_serial_number()).not_valid_before(de).not_valid_after(ate)
         .add_extension(x509.BasicConstraints(ca=ca, path_length=limite), critical=True))
    if dominio:
        b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName(dominio)]), critical=False)
    return b.sign(k_emissor, hashes.SHA256()).public_bytes(serialization.Encoding.PEM)


K_RAIZ, K_MEIO, K_FOLHA = chave(), chave(), chave()
RAIZ = certificado('Raiz', K_RAIZ, 'Raiz', K_RAIZ, ca=True)
MEIO = certificado('Meio', K_MEIO, 'Raiz', K_RAIZ, ca=True)
FOLHA = certificado('Folha', K_FOLHA, 'Meio', K_MEIO, dominio=assinatura.DOMINIO)


def confiar():
    """Troca só a lista de raízes e o download; o resto da verificação é o real."""
    c = assinatura.ler(RAIZ)[0]
    assinatura.raizes = lambda: {c.subject.sha256: [c]}
    assinatura.baixar = lambda url: FOLHA + MEIO


def fala(intencao=None, pergunta=None, tipo='IntentRequest', aparelho='1' * 32, skill=SKILL, quando=None, req=None):
    r = dict(type=tipo, requestId=req or str(uuid.uuid4()),
             timestamp=(quando or datetime.datetime.now(datetime.timezone.utc)).strftime('%Y-%m-%dT%H:%M:%SZ'))
    if intencao:
        r['intent'] = dict(name=intencao, slots=dict(pergunta=dict(name='pergunta', value=pergunta)))
    return json.dumps(dict(version='1.0', request=r, context=dict(System=dict(
        application=dict(applicationId=skill), device=dict(deviceId=aparelho))))).encode()


def cabecalhos(corpo, k=None, url=URL):
    s = (k or K_FOLHA).sign(corpo, padding.PKCS1v15(), hashes.SHA256())
    return {'SignatureCertChainUrl': url, 'Signature-256': base64.b64encode(s).decode()}
