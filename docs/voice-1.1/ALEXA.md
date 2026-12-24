# Echo original: skill Central Domus

**Caminho recomendado:** [site próprio na KingHost](../kinghost/README.md), sem AWS e sem túnel. Este documento descreve a
alternativa com Lambda.

O Echo continua sendo Alexa. A skill só leva perguntas ao Studio. Nenhum firmware, vínculo ou rotina é alterado.
O passo a passo de Cloudflare, Lambda e console da Amazon está nas etapas 5 e 6 de [VOZ.md](../../studio/VOZ.md).

**Situação:** Lambda e frases testadas com chamadas simuladas. Nada foi publicado e nenhum Echo foi usado.
Criar os serviços na Amazon, na AWS e na Cloudflare pode ter custo e depende de sua autorização.

## Caminho

Echo → Amazon → Lambda → túnel protegido → `POST /voice` (porta 8011) → Studio. Este caminho usa a internet mesmo com modelo local.

| Proteção | Onde |
|---|---|
| ID da skill conferido | Lambda, `SKILL_ID` |
| Aparelho na lista | Lambda, `ALLOWED_DEVICES`, e **Terminais** no Studio |
| Acesso ao túnel | Service Token da Cloudflare |
| Token da ponte | `VOICE_TOKEN` |
| Só HTTPS, só `/voice`, sem redirecionamento | Lambda |

Se decidir usar o túnel, permita apenas `POST /voice` na porta 8011 e bloqueie os demais caminhos. Nunca o painel (8787), o backend, o banco, a câmera ou o Ollama.

## Atualizar da 1.0

1. Cole o novo [lambda_function.py](../../studio/integrations/lambda_function.py) e faça Deploy. As variáveis são as mesmas.
2. Cole o novo [pt-BR.json](../../studio/integrations/pt-BR.json) e refaça o Build. As frases com "entrada" saíram, pois a
   câmera pode não ver a entrada.
3. No painel, cadastre o Echo em **Terminais**, tipo "Echo original (skill)", com o mesmo hash de 64 caracteres da Lambda.
   Escolha as câmeras e permissões dele.

Antes do primeiro cadastro, a v1 aceita perguntas locais dos aparelhos permitidos na Lambda.
Visão e Gemini exigem cadastro no Studio. Após o primeiro Echo, a lista continua obrigatória
mesmo se o último aparelho for excluído.

## Autorizar um Echo

1. Diga "Alexa, abrir Central Domus". A resposta deve ser "Este aparelho ainda não foi autorizado".
2. No CloudWatch, procure "Dispositivo pendente" no horário exato. Copie o hash para `ALLOWED_DEVICES`.
3. Cadastre o mesmo hash no Studio. O simulador da Amazon tem outro hash.

O hash identifica o aparelho, não a pessoa. Qualquer um perto do Echo pode perguntar.

## Frases

| Diga | Resultado |
|---|---|
| "Alexa, abrir Central Domus" | abre a skill |
| "na câmera, há uma cadeira" | nova captura da câmera autorizada |
| "verifique a câmera" | descrição da cena |
| "resultado" | última resposta desse aparelho, por até 50 s, sem nova foto |
| "pergunte quanto é sete vezes oito" | pergunta geral |
| "sair" | fecha a skill |

A Amazon espera cerca de 8 s. O Studio responde em até 3,4 s com o resultado ou com uma pendência, e a Lambda desiste em 5 s.

Com mais de uma câmera autorizada no aparelho, cite o cômodo. A v1 não tem conversa de esclarecimento.

## Sonoff

- Continuam na Alexa, **fora da skill**: "Alexa, acenda a luz do escritório".
- Não exponha à Alexa, pelo Home Assistant, dispositivos que ela já controla. Isso cria nomes duplicados.
- A skill não liga nem desliga nada. Ação por voz do Studio existe só na v2, desativada por padrão e limitada às entidades autorizadas.
- Se um Sonoff falhar, teste fora da skill e no eWeLink. Se só a skill falhar, veja **Diagnóstico** no painel. São caminhos independentes.
- Depois de instalar, repita uma luz e uma rotina que já funcionavam.
