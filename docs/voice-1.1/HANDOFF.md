# Entrega da 1.1 para revisão

Para o Codex, Prompt B. Data: 24/12/2026. Base: `68876a4`, com alterações locais **sem commit**.

**Situação:** F0 a F6 implementadas e testadas com simulações. Docker, aparelhos físicos e Gemini real não foram testados. O ZIP não
foi gerado. Nada foi publicado, ativado ou enviado, e nenhum equipamento foi operado.

## Começar por aqui

```bash
bash tests/run_wsl.sh            # 65 testes, cerca de 15 s
bash tests/upgrade_rollback.sh   # 1.0 → 1.1 → 1.0; usa as portas 8787 e 8011
```

O usuário pediu que os testes rodem no **WSL**. Os ambientes desta máquina estão em `~/dm11`. O teste do painel é a exceção e
roda no Windows. Receitas e resultados: [VALIDACAO.md](VALIDACAO.md).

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
| Textos | `LEIA_PRIMEIRO.md`, `studio/VOZ.md`, `docs/`, `integrations/echo_dot_assist/upstream.lock.json` | |

`studio/test_studio.py` não foi alterado.

## Pendente

| Item | Quem |
|---|---|
| Revisão independente do diff e dos arquivos novos | Codex |
| Construir a imagem Docker e subir o Compose. O Docker Desktop ficou desligado porque contêineres `unless-stopped` poderiam voltar; combine com o usuário | Codex, com o usuário |
| ZIP `DomusMind_1.1.zip` e T16 | Codex |
| Receita dos ambientes de teste a partir do zero | Codex, se possível |
| Captura `studio/painel.png` ainda é da 1.0 | Codex |
| Echo, satélite, câmeras, Sonoff e áudio | Prompt C, com o usuário |

## Pontos que merecem atenção na revisão

1. A v1 aceita qualquer aparelho liberado na Lambda até o primeiro Echo ser cadastrado. É proposital e o painel avisa.
2. Sem `ASSIST_TOKEN`, o `VOICE_TOKEN` atende todos os tipos de terminal na v2.
3. `settings.v1.bak` não é atualizado se a pessoa reverter, mudar a configuração e atualizar de novo.
4. O modelo padrão `gemma3:4b` não está instalado nesta máquina. Não o troquei: a escolha é do usuário.
5. O spy de rede observa o Studio. Não substitui um bloqueio real de saída.

## No pacote

Excluir `.env`, `.state`, `settings.bin`, `__pycache__`, `node_modules`, `.next` e ambientes virtuais. Incluir os arquivos novos, que
ainda **não são rastreados** pelo Git: um `git archive` os deixaria de fora.

A divisão de arquivos entre os agentes está em [DIVISAO.md](DIVISAO.md). Com esta entrega, o Codex pode editar qualquer arquivo da 1.1.
