# Validação da 1.1

Executada em 24/12/2026 na própria Precision. Câmeras, casa, terminais e Gemini foram simulados,
salvo na seção [Câmera e cadeia da Alexa com modelo real](#câmera-e-cadeia-da-alexa-com-modelo-real).

| Sigla | Ambiente |
|---|---|
| WSL | Ubuntu 24.04; Python 3.12.3 (Studio e backend) e 3.14.11 (Home Assistant 2026.10.4) |
| Windows | Windows 11, Chrome instalado, Python 3.11 no painel da revisão, RTX A2000 12 GB |

## Comandos

| Comando | Ambiente | Resultado final |
|---|---|---|
| `bash tests/run_wsl.sh` | WSL | 93 de 93. Studio original 11, política 9, migração 3, v2 30, Lambda 4, Home Assistant 13, KingHost 14, backend 9 |
| `bash tests/upgrade_rollback.sh` | WSL | 6 de 6 |
| `bash tests/kinghost/implantacao.sh` | WSL | instalação da KingHost refeita em pasta temporária |
| `python -B tests/panel/check_panel.py <pasta das telas>` | Windows | 39 de 39, em 1280 e 390 px, sem erro no console |
| `python -B studio/test_studio.py` antes das mudanças | WSL | 11 de 11 |

### Revisão independente e repetição no ZIP

No WSL, dentro da pasta `DomusMind` extraída, use os ambientes do Precision e indique o
repositório local que contém a base 1.0. O ZIP não contém histórico Git. O teste de
reversão lê a base com `git archive` e usa uma pasta temporária. A rede de teste
tem somente loopback e exige suporte a `unshare -Urn` e `ip`.

```bash
export DM_BASE_REPO=/mnt/d/Projetos/DomusMind
export DM_VENVS="$HOME/dm11"
bash tests/isolated_wsl.sh
unshare -Urn bash -ec 'ip link set lo up; ~/dm11/studio/bin/python -B tests/bench/skill_pending.py'
```

No PowerShell, com Docker Desktop ativo no contexto local `desktop-linux`, execute
`python -B tests/docker_studio.py`. Ele cria um projeto temporário, confere os
dois arquivos Compose, constrói a imagem e testa o serviço sem rede externa,
sem portas publicadas e com `/data` temporário. Verifica o painel, health,
gravação e autenticação na ponte. Executa 57 testes que também fazem parte dos 93.
Remove apenas o projeto de teste e a imagem local correspondente.

## T01–T16

| ID | Situação | Evidência | Natureza e limite |
|---|---|---|---|
| T01 Instalação limpa | **aprovado** | `upgrade_rollback.sh` e `docker_studio.py` | WSL e Docker Engine 29.6.2 no Docker Desktop, credenciais sintéticas |
| T02 Atualização da 1.0 | **aprovado** | `upgrade_rollback.sh`, `test_store.py` | servidores 1.0 e 1.1 reais, dados sintéticos |
| T03 Suíte original | **aprovado** | `test_studio.py`, sem alteração | simulado |
| T04 HA real de teste | **aprovado** | `test_config_flow`, `test_load_ask_unload` | núcleo real do HA em pytest, Studio real por HTTP. Não é o processo `hass` completo |
| T05 Terminal simulado | **aprovado** | `test_load_ask_unload`, `test_follow_up_as_echo_dot_assist`, `test_tts_return_channels` | pipeline real até TTS_END com gerador de mídia simulado e canais distintos. Sem áudio físico |
| T06 Dois terminais | **aprovado** | `test_two_terminals_do_not_mix`, `test_origin_comes_from_assist` | câmeras sintéticas |
| T07 Origem ausente ou revogada | **aprovado** | `test_untrusted_origin_never_captures`, `test_credentials_are_separate`, `test_wrong_link_is_refused` | capturas contadas: zero |
| T08 Câmera inexistente ou desligada | **aprovado** | `test_missing_or_dead_camera`; `backend/tests/test_voice_routes.py` | falha simulada |
| T09 EMEET e celular | **EMEET aprovada; celular simulado** | `check_panel.py` e teste manual com a câmera | celular só por largura de 390 px |
| T10 Privacidade local | **aprovado em rede isolada** | `test_strict_local_has_no_external_call`, `test_ollama_failure_does_not_fall_back` | transporte simulado no WSL com apenas loopback. Não certifica a rede doméstica |
| T11 Gemini simulado | **aprovado** | `test_gemini_simulated` | nenhuma chamada real |
| T12 Skill lenta, repetida e expirada | **aprovado** | `test_slow_repeated_and_expired`, `test_voice_timing`, `test_lambda.py` | tempo simulado |
| T13 Conteúdo adverso em imagem | **aprovado** | `test_text_in_image_runs_nothing` | resposta do modelo simulada |
| T14 HA e Sonoff | **entidade virtual aprovada; Sonoff não executado** | `test_virtual_entity`, `test_panel_only_tests_virtual_entities` | API do HA simulada |
| T15 Referência Gamer92000 | **caso adaptado aprovado; hardware não executado** | `test_follow_up_as_echo_dot_assist`, `test_failed_bridge_does_not_storm` | sem protocolo ESPHome nem áudio. Veja [REUSO.md](REUSO.md) |
| T16 Pacote final | **aprovado em ambiente de teste** | CRC, raiz única, inventário, inspeção de credenciais e nova execução após extração | scripts de inicialização conferidos por sintaxe. Compose exercitado com sobreposição isolada |

## Não executado

| Item | O que falta |
|---|---|
| Rede compartilhada com HA de produção | o arquivo opcional passou em `config -q`. Sem conexão com a casa |
| Gemini com câmera e microfone reais | uso pelo próprio usuário; com dados sintéticos, funcionou em 25/12/2026 |
| Hikvision real | IP atual, canal e credencial; o endereço de exemplo não respondeu |
| Skill em um Echo | site publicado, conta da Amazon e autorização |
| Satélite, áudio, Whisper e Piper | aparelho e pipeline configurados |
| Sonoff | teste assistido de uma luz e uma rotina |
| YOLO | não avaliado |

## Medições

Os dois scripts que usam Ollama real substituem configurações. Execute apenas contra
uma instância descartável, com credenciais de teste e `DM_DISPOSABLE_BENCH=1`.
As medições de Ollama abaixo são da entrega inicial.

Windows, Ollama real, ponte v2, cena desenhada, 30 consultas por cenário mais a primeira. Reproduzir:
`tests/bench/bench_bridge.py <modelo>`.

| Modelo | Cenário | p50 | p95 | Acertos | VRAM |
|---|---|---|---|---|---|
| `qwen3.5:4b` | texto | 266 ms | 391 ms | 28 de 31 | ~5,0 GB |
| `qwen3.5:4b` | visão | 578 ms | 797 ms | 28 de 31 | |
| `gemma4:e4b` | texto | 235 ms | 282 ms | 31 de 31 | ~9,5 GB |
| `gemma4:e4b` | visão | 515 ms | 547 ms | 0 de 31 | |

- O critério de visão é rígido. O `gemma4:e4b` descrevia "dois objetos retangulares", sem afirmar que eram caixas.
- Primeira resposta, com o modelo fora da memória: `qwen3.5:4b` 6,7 s em texto e 22,1 s em visão; `gemma4:e4b` 10,6 s em texto.
  Na skill, isso gera pendência; diga "resultado" em seguida.
- Um desenho não mede precisão com câmera real. Os tempos não incluem voz nem a captura RTSP.
- Custo observado: nenhum, pois só o modelo local foi usado.

### Câmera e cadeia da Alexa com modelo real

Windows, Studio no Docker, Ollama real, modo local estrito. Os scripts foram temporários e nenhuma imagem foi gravada.

**EMEET PIXY pelo painel.** A câmera desligou logo após a captura nos dois testes.

| Quadro | Modelo | Descrever, com carga | Demais perguntas |
|---|---|---|---|
| 640×480 | `qwen3.5:4b` | 7,9 s | ~1,1 s |
| 640×480 | `gemma4:e4b` | 7,9 s | ~0,4 s |
| 640×480 | `qwen3.5:9b` | 16,5 s | 0,8 a 2,3 s |
| 640×480 | `gemma4:12b` | 29,9 s | ~0,8 s |
| 1280×720 | `qwen3.5:4b` | 9,9 s | 1,2 a 1,7 s |

No primeiro quadro, os quatro modelos descreveram o mesmo ambiente e nenhum afirmou ver céu; um discordou dos demais sobre haver
uma caixa. São dois quadros, sem gabarito conferido: não medem precisão.

**Cadeia da Alexa.** Alexa e câmera simuladas; site, agente, Studio no Docker e `qwen3.5:4b` reais, com o modelo já carregado.
Oito pedidos respondidos sem precisar de "resultado": mediana de 1,1 s e máximo de 1,5 s. Não inclui internet, voz nem a Amazon.
As cinco etapas da tela Ajuda ficaram prontas.

### 1.0 e 1.1, mesma máquina, modelo e imagem

`POST /ask` com `gemma4:e4b`, por `tests/bench/compare_versions.py`. A imagem fixa favorece o cache do Ollama.

| Versão | Texto | Imagem |
|---|---|---|
| 1.0 | 0 de 5; p50 3656 ms até o erro | 0 de 6; p50 3421 ms até o erro |
| 1.1 | 30 de 30; p50 328 ms, p95 344 ms | 30 de 30; p50 297 ms, p95 391 ms |

A diferença vem de desativar o raciocínio do modelo, que esgotava o limite da resposta na 1.0. **Não** indica que a 1.1 seja
mais rápida com modelos sem raciocínio: isso não foi medido.

### Metas do piloto

| Meta | Situação |
|---|---|
| Zero troca de câmera ou terminal | atingida nos testes |
| Zero saída externa com bloqueio | atingida no teste HTTP em rede isolada |
| Zero ação duplicada | atingida com entidade virtual |
| Resposta inicial da ponte em até 4 s | `skill_pending.py` em ASGI local, 30/30 pendências recuperadas em três lotes de dez terminais. p50 de 3446 ms e p95 de 3467 ms para a resposta inicial com captura atrasada artificialmente em 3,6 s. Exclui rede, Lambda, síntese e Alexa |

## Ambientes de teste

`tests/run_wsl.sh` usa `~/dm11`, ou a pasta em `DM_VENVS`. Com o [uv](https://docs.astral.sh/uv/) no WSL, na raiz do projeto:

```bash
E=~/dm11
uv venv -p 3.12 $E/studio && uv pip install -p $E/studio/bin/python -r studio/requirements.txt
uv venv -p 3.12 $E/backend && uv pip install -p $E/backend/bin/python -r backend/tests/requirements.txt
uv venv -p 3.9 $E/kh3.9 && uv pip install -p $E/kh3.9/bin/python virtualenv -r tests/kinghost/requirements.txt
uv venv -p 3.14 $E/ha && uv pip install -p $E/ha/bin/python -r tests/ha/requirements.txt
bash tests/run_wsl.sh
```

`pymicro-vad` e `pyspeex-noise` podem exigir um compilador C++. Aqui não havia `g++` e foi usado o `ziglang`, com um
adaptador. A receita acima, em ambiente novo e com `g++`, não foi executada por inteiro.

O painel roda no Windows porque o navegador no WSL exige uma biblioteca que depende de `sudo`:

```powershell
python -m venv $env:TEMP\dm-painel
& $env:TEMP\dm-painel\Scripts\python -m pip install -r studio/requirements.txt playwright
& $env:TEMP\dm-painel\Scripts\python -B tests/panel/check_panel.py $env:TEMP\dm-telas
```
