import datetime
import hashlib
import hmac
import json
import logging
import time

from django.conf import settings
from django.db import IntegrityError
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET, require_POST

from . import assinatura
from .models import Aparelho, Estado, Pedido

log = logging.getLogger('domus')

ESPERA = 5.5      # a Alexa desiste em cerca de 8 s
TOLERANCIA = 150  # segundos de diferença aceitos pela Amazon
GUARDA = 120      # segundos até apagar uma pergunta
ENTREGA = 20      # depois disso a pergunta não vai mais para casa
CONVERSA = 120    # tempo de busca rápida após cada fala
SEM_CASA = 20     # segundos sem contato até considerar o computador desligado
RAPIDO, LENTO = 0.4, 3

ACOES = {
    'EntradaIntent': 'camera',
    'CameraPerguntaIntent': 'camera',
    'ResultadoIntent': 'result',
    'PerguntaIntent': 'ask',
}
DESLIGADO = 'O computador do Domus está desligado ou sem internet.'
DEMORA = 'Ainda estou processando. Diga resultado em alguns segundos.'


def falar(texto, fim=False):
    r = {'outputSpeech': {'type': 'PlainText', 'text': texto}, 'shouldEndSession': fim}
    if not fim:
        r['reprompt'] = {'outputSpeech': {
            'type': 'PlainText',
            'text': 'Diga verifique a câmera, resultado, pergunte ou sair.'}}
    return JsonResponse({'version': '1.0', 'response': r})


def limpar(agora):
    Pedido.objects.filter(criado__lt=agora - GUARDA).delete()


def estado():
    return Estado.objects.get_or_create(pk=1)[0]


@require_GET
def situacao(request):
    return HttpResponse('Domus no ar.', content_type='text/plain; charset=utf-8')


@require_POST
def alexa(request):
    corpo = request.body
    try:
        assinatura.conferir(request.headers.get('SignatureCertChainUrl'),
                            request.headers.get('Signature-256'), corpo)
        dados = json.loads(corpo)
        req, sistema = dados['request'], dados['context']['System']
        quando = datetime.datetime.fromisoformat(req['timestamp'].replace('Z', '+00:00'))
        if abs(time.time() - quando.timestamp()) > TOLERANCIA:
            raise ValueError('horário')
        if sistema['application']['applicationId'] != settings.SKILL_ID:
            raise ValueError('skill')
        codigo = hashlib.sha256(sistema['device']['deviceId'].encode()).hexdigest()
        pedido_id = hashlib.sha256(req['requestId'].encode()).hexdigest()
        tipo = req['type']
        intencao = req.get('intent') or {}
        nome = intencao.get('name')
        pergunta = ((intencao.get('slots') or {}).get('pergunta') or {}).get('value') or ''
    except (assinatura.Invalida, KeyError, ValueError, TypeError, AttributeError) as erro:
        # Só o tipo: o conteúdo pode ter a pergunta ou o código do aparelho.
        log.warning('Pedido recusado: %s', type(erro).__name__)
        return HttpResponse(status=400)

    if tipo == 'SessionEndedRequest':
        return JsonResponse({'version': '1.0', 'response': {}})

    agora = time.time()
    limpar(agora)
    aparelho, novo = Aparelho.objects.get_or_create(codigo=codigo, defaults={'visto': agora})
    if not novo:
        Aparelho.objects.filter(pk=aparelho.pk).update(visto=agora)
    if not aparelho.autorizado:
        return falar('Este aparelho ainda não foi autorizado.', True)
    if nome in ('AMAZON.CancelIntent', 'AMAZON.StopIntent'):
        return falar('Até logo.', True)

    casa = estado()
    Estado.objects.filter(pk=1).update(ativo_ate=agora + CONVERSA)
    if agora - casa.casa_vista > SEM_CASA:
        return falar(DESLIGADO, True)
    acao = ACOES.get(nome)
    if not acao:
        return falar('Domus pronto. Diga verifique a câmera ou pergunte seguido da sua pergunta.')
    if acao == 'result':
        pergunta = ''

    try:
        Pedido.objects.create(request_id=pedido_id, aparelho=codigo, acao=acao,
                              pergunta=str(pergunta)[:400], criado=agora)
    except IntegrityError:
        pass  # a Amazon repetiu o pedido: espera a mesma resposta
    fim = time.monotonic() + ESPERA
    while time.monotonic() < fim:
        resposta = (Pedido.objects.filter(request_id=pedido_id, aparelho=codigo)
                    .values_list('resposta', flat=True).first())
        if resposta:
            return falar(resposta)
        time.sleep(0.15)
    return falar(DEMORA)


def _casa(request):
    """Cabeçalho próprio: o Apache costuma descartar o Authorization antes do Django."""
    enviado = request.headers.get('X-Domus-Token', '')
    return hmac.compare_digest(enviado.encode(), settings.RELAY_TOKEN.encode())


@require_POST
def buscar(request):
    """O computador de casa pergunta se há algo a fazer. Cada pedido sai uma vez só."""
    if not _casa(request):
        return HttpResponse(status=403)
    agora = time.time()
    casa = estado()
    if agora - casa.casa_vista > 5:
        Estado.objects.filter(pk=1).update(casa_vista=agora)
        limpar(agora)
    pedidos = []
    for p in Pedido.objects.filter(levado=False, criado__gt=agora - ENTREGA).order_by('criado')[:4]:
        if Pedido.objects.filter(pk=p.pk, levado=False).update(levado=True):
            pedidos.append({'action': p.acao, 'device': p.aparelho, 'question': p.pergunta,
                            'request_id': p.request_id})
    return JsonResponse({'pedidos': pedidos, 'espera': RAPIDO if agora < casa.ativo_ate else LENTO})


@require_POST
def responder(request):
    if not _casa(request):
        return HttpResponse(status=403)
    try:
        dados = json.loads(request.body)
        pedido, fala = dados['request_id'], dados['speech']
        if not isinstance(pedido, str) or not isinstance(fala, str) or not fala.strip():
            raise ValueError
    except (KeyError, ValueError, TypeError):
        return HttpResponse(status=400)
    Pedido.objects.filter(request_id=pedido, levado=True, resposta='').update(resposta=fala[:600])
    return JsonResponse({'ok': True})
