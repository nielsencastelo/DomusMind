from django.db import models


class Pedido(models.Model):
    """Pergunta em trânsito. É apagada em dois minutos."""

    request_id = models.CharField(max_length=64, unique=True)
    aparelho = models.CharField(max_length=64)
    acao = models.CharField(max_length=10)
    pergunta = models.CharField(max_length=400, blank=True)
    resposta = models.CharField(max_length=600, blank=True)
    levado = models.BooleanField(default=False)
    criado = models.FloatField(db_index=True)


class Aparelho(models.Model):
    """Echo identificado pelo SHA-256 do código da Amazon."""

    codigo = models.CharField(max_length=64, unique=True)
    autorizado = models.BooleanField(default=False)
    visto = models.FloatField()


class Estado(models.Model):
    """Linha única: último contato do computador de casa e até quando a conversa está ativa."""

    casa_vista = models.FloatField(default=0)
    ativo_ate = models.FloatField(default=0)
