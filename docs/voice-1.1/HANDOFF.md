# Entrega do DomusMind Studio 1.1

Revisão de 24/12/2026. Base 1.0 em `68876a4`, implementação em `5cd004a`,
parte das correções em `da393ce` e alterações locais da revisão final.
O arquivo `VERSION` da raiz identifica o backend original. O health do Studio informa 1.1.0.

## Verificação no Precision

Na raiz da cópia de desenvolvimento, use `bash tests/isolated_wsl.sh` no WSL.
No PowerShell, execute `python -B tests/docker_studio.py` com Docker Desktop já ativo.
Na cópia extraída, indique a base Git conforme [VALIDACAO.md](VALIDACAO.md).
A suíte de 93 testes inclui os 11 testes originais, 13 do Home Assistant, 14 da KingHost e 9 do backend.
O painel foi conferido em 1280 e 390 px. Uma webcam USB real foi testada. Não houve publicação, envio ao Gemini ou teste com outros aparelhos.

| Documento | Conteúdo |
|---|---|
| [BASELINE.md](BASELINE.md) | Estado antes das mudanças |
| [CONTRATO_V2.md](CONTRATO_V2.md) | Ponte de voz: campos, estados, códigos e repetição |
| [REUSO.md](REUSO.md) | Inventário de reúso e revisão upstream lida |
| [VALIDACAO.md](VALIDACAO.md) | T01–T16, medições e pendências |
| [INSTALACAO_HA.md](INSTALACAO_HA.md), [ALEXA.md](ALEXA.md), [ROLLBACK.md](ROLLBACK.md) | Guias do usuário |
| [Não quebrar](../studio/nao-quebrar.md), [decisões](../studio/decisoes.md), [limitações](../studio/limitacoes.md) | Antes de editar o Studio |

Revisão upstream lida: `b4016c4371298fbbaeee1867ddc8322161757c41`. Dois testes foram adaptados, com licença; nenhum código em C foi importado.

## Alterações

| Fase | Arquivos | Resultado |
|---|---|---|
| F1 | `studio/server.py`; novos `models.py`, `store.py`, `policy.py`, `tasks.py` | v2, cadastros, migração com backup, modo local estrito |
| F1 | `studio/Dockerfile`, `.dockerignore`, `setup_studio.py` | incluem os módulos novos; `ASSIST_TOKEN` só em `.env` novo |
| F2 | `custom_components/domusmind/`, `studio/compose.ha.yaml` | agente do Assist, configuração pela interface, rede opcional |
| F3 | `studio/server.py`; `backend/app/{agents/orchestrator,api/v1/chat,api/v1/vision,repositories/room_repo,services/vision_service}.py` | consulta sem ações; câmera inexistente dá erro. **O backend foi feito pelo Codex** |
| F4 | `studio/integrations/{lambda_function.py,pt-BR.json,ha-automation.yaml}` | sem redirecionamento, erros sem segredo, frases sem cômodo, terminal vindo do `device_id` |
| F5 | `studio/web/{index.html,ui.js,style.css}` | Central, Terminais, Assistente, Visão, Automação e Diagnóstico |
| F6 | `studio/test_{policy,store,v2,lambda}.py`, `studio/testkit.py`, `tests/`, `backend/tests/` | testes e medições |
| Alexa | `kinghost/`, `studio/relay_agent.py`, `studio/compose.kinghost.yaml`, `tests/kinghost/` | site próprio no lugar de Lambda e túnel; [guia](../kinghost/README.md) |
| Ajuda | `studio/web/`, `studio/server.py`, `studio/relay_agent.py`, `INICIAR.ps1`, `iniciar.sh`, `docs/alexa/` | primeiro uso, tela Ajuda, estado do agente e [guia da Alexa](../alexa/README.md) |
| Textos | `README.md`, `scripts/empacotar.py`, `LEIA_PRIMEIRO.md`, `studio/VOZ.md`, `docs/`, `integrations/echo_dot_assist/upstream.lock.json` | |

`studio/test_studio.py` não foi alterado.

## Correções da revisão

- A ponte verifica a origem do satélite, o identificador de resposta, os cancelamentos atrasados
  e os reenvios da Lambda. Uma fila cheia preserva os IDs recentes.
- Ações usam o alvo completo. Mudar de assunto durante um esclarecimento não executa a ordem anterior.
  Terminais simulados ficam restritos à conversa e à câmera sintética.
- Antes do primeiro cadastro, a v1 aceita texto local. Visão exige terminal cadastrado.
  Excluir o último Echo não reabre o acesso. Em atualização, configure um `ASSIST_TOKEN`
  próprio para separar o agente v2 da Lambda. O YAML v1 ainda compartilha `VOICE_TOKEN`.
- A migração preserva o backup anterior e atualiza a cópia de reversão. O painel descarta o quadro
  ao trocar de câmera. As seis seções ficam visíveis no celular.
- O Dockerfile inclui o modelo pt-BR da skill. Os scripts Bash usam LF. A distribuição contém
  os notebooks sem saídas, anexos ou metadados pessoais, e a captura do painel é sintética.
- Os 14 arquivos públicos em `upstream.lock.json` foram conferidos por SHA-256 na revisão indicada.

## O que depende do ambiente real

Publicar o site na KingHost e testar com a Amazon real. Validar Whisper e Piper, reprodução no satélite, Hikvision, skill no Echo autorizado,
uma luz e uma rotina Sonoff. Gemini real depende de autorização de custo e privacidade.
Não houve alteração de firmware. O painel deve usar um modelo instalado com suporte a visão.
O bloqueio externo dos testes não configura o firewall da instalação.
