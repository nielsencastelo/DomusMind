"""Confere se o pedido veio da Amazon, como exige a documentação da Alexa.

Só Python puro (asn1crypto) e certificados raiz do certifi. Aceita apenas RSA com SHA-256.
https://developer.amazon.com/en-US/docs/alexa/custom-skills/host-a-custom-skill-as-a-web-service.html
"""

import base64
import datetime
import hashlib
import hmac
import posixpath
import urllib.request
from urllib.parse import urlsplit

import certifi
from asn1crypto import pem, x509

DOMINIO = 'echo-api.amazon.com'
PREFIXO_SHA256 = bytes.fromhex('3031300d060960864801650304020105000420')
_certificados = {}
_raizes = {}


class Invalida(Exception):
    pass


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def endereco(url):
    """URL normalizada do certificado, ou recusa. Impede buscar qualquer outro lugar."""
    try:
        p = urlsplit(url)
        porta = p.port
    except ValueError:
        raise Invalida('endereço')
    caminho = posixpath.normpath(p.path)
    if (p.scheme.lower() != 'https' or (p.hostname or '').lower() != 's3.amazonaws.com'
            or porta not in (None, 443) or p.username is not None or p.query or p.fragment
            or '%' in p.path or '\\' in p.path or not caminho.startswith('/echo.api/')):
        raise Invalida('endereço')
    return 'https://s3.amazonaws.com' + caminho


def baixar(url):
    try:
        with urllib.request.build_opener(_SemRedirecionar()).open(url, timeout=3) as r:
            return r.read(65536)
    except OSError:
        raise Invalida('download')


def ler(dados):
    try:
        return [x509.Certificate.load(der) for nome, _, der in pem.unarmor(dados, multiple=True)
                if nome == 'CERTIFICATE']
    except (ValueError, TypeError):
        raise Invalida('certificado')


def raizes():
    if not _raizes:
        with open(certifi.where(), 'rb') as f:
            for c in ler(f.read()):
                _raizes.setdefault(c.subject.sha256, []).append(c)
    return _raizes


def rsa_sha256(cert, assinatura, dados):
    """RSASSA-PKCS1-v1_5: monta o bloco esperado e compara inteiro, sem interpretar o recebido."""
    chave = cert.public_key
    if chave.algorithm != 'rsa':
        return False
    n = chave['public_key'].parsed['modulus'].native
    e = chave['public_key'].parsed['public_exponent'].native
    tamanho = (n.bit_length() + 7) // 8
    if n.bit_length() < 2048 or e < 3 or len(assinatura) != tamanho:
        return False
    recebido = pow(int.from_bytes(assinatura, 'big'), e, n).to_bytes(tamanho, 'big')
    fim = PREFIXO_SHA256 + hashlib.sha256(dados).digest()
    esperado = b'\x00\x01' + b'\xff' * (tamanho - len(fim) - 3) + b'\x00' + fim
    return hmac.compare_digest(recebido, esperado)


def valido_em(cert, agora):
    v = cert['tbs_certificate']['validity']
    return v['not_before'].native <= agora <= v['not_after'].native


def autoridade(cert, abaixo):
    """Pode assinar certificados, com o limite de intermediárias respeitado."""
    limites, uso = cert.basic_constraints_value, cert.key_usage_value
    if limites is None or not limites['ca'].native:
        return False
    maximo = limites['path_len_constraint'].native
    return (maximo is None or abaixo <= maximo) and (uso is None or 'key_cert_sign' in uso.native)


def assinado_por(cert, emissor):
    algoritmo = cert['signature_algorithm']
    return (cert.issuer == emissor.subject
            and algoritmo['algorithm'].native == 'sha256_rsa'
            and cert['tbs_certificate']['signature']['algorithm'].native == 'sha256_rsa'
            and rsa_sha256(emissor, cert['signature_value'].native, cert['tbs_certificate'].dump()))


# Extensões críticas que este código entende. Qualquer outra recusa o certificado.
CONHECIDAS = {'basic_constraints', 'key_usage', 'extended_key_usage', 'subject_alt_name',
              'certificate_policies'}


def conferir_cadeia(certs, agora):
    if not certs or len(certs) > 6:
        raise Invalida('cadeia')
    folha = certs[0]
    if DOMINIO not in [n.lower() for n in folha.valid_domains]:
        raise Invalida('domínio')
    uso = folha.extended_key_usage_value
    if folha.ca or (uso is not None and 'server_auth' not in uso.native):
        raise Invalida('uso')
    atual = folha
    for i in range(len(certs)):
        if not valido_em(atual, agora) or atual.critical_extensions - CONHECIDAS:
            raise Invalida('validade')
        for raiz in raizes().get(atual.issuer.sha256, ()):
            if valido_em(raiz, agora) and autoridade(raiz, i) and assinado_por(atual, raiz):
                return folha
        proximo = certs[i + 1] if i + 1 < len(certs) else None
        if proximo is None or not autoridade(proximo, i) or not assinado_por(atual, proximo):
            break
        atual = proximo
    raise Invalida('cadeia')


def conferir(url, assinatura, corpo):
    """Levanta Invalida se o corpo não foi assinado pela Alexa."""
    url = endereco(url or '')
    agora = datetime.datetime.now(datetime.timezone.utc)
    certs = _certificados.get(url)
    if certs is None:
        certs = ler(baixar(url))
    folha = conferir_cadeia(certs, agora)
    if len(_certificados) > 8:
        _certificados.clear()
    _certificados[url] = certs
    try:
        recebida = base64.b64decode(assinatura or '', validate=True)
    except ValueError:
        raise Invalida('assinatura')
    if not rsa_sha256(folha, recebida, corpo):
        raise Invalida('assinatura')
