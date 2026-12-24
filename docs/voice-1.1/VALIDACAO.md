# Validação da 1.1

Executada em 24/12/2026 na própria Precision. **Nada aqui é validação física**: câmeras, casa, terminais e Gemini foram
simulados. O Ollama foi real só nas medições.

| Sigla | Ambiente |
|---|---|
| WSL | Ubuntu 24.04; Python 3.12.3 (Studio e backend) e 3.14.11 (Home Assistant 2026.10.4) |
| Windows | Windows 11, Chrome instalado, Python 3.12, RTX A2000 12 GB |

## Comandos

| Comando | Ambiente | Resultado final |
|---|---|---|
| `bash tests/run_wsl.sh` | WSL | 65 de 65, em 15 s: Studio original 11, política 8, migração 2, v2 20, Lambda 4, Home Assistant 11, backend 9 |
| `bash tests/upgrade_rollback.sh` | WSL | 6 de 6 |
| `python -B tests/panel/check_panel.py <pasta das telas>` | Windows | 22 de 22, em 1280 e 390 px, sem erro no console |
| `python -B studio/test_studio.py` antes das mudanças | WSL | 11 de 11 |

## T01–T16

| ID | Situação | Evidência | Natureza e limite |
|---|---|---|---|
| T01 Instalação limpa | **aprovado sem Docker; Docker não executado** | `upgrade_rollback.sh`: segredos gerados uma vez e health | servidor real no WSL. **A imagem Docker não foi construída** |
| T02 Atualização da 1.0 | **aprovado** | `upgrade_rollback.sh`, `test_store.py` | servidores 1.0 e 1.1 reais, dados sintéticos |
| T03 Suíte original | **aprovado** | `test_studio.py`, sem alteração | simulado |
| T04 HA real de teste | **aprovado** | `test_config_flow`, `test_load_ask_unload` | núcleo real do HA em pytest, Studio real por HTTP. Não é o processo `hass` completo |
| T05 Terminal simulado | **aprovado** | `test_load_ask_unload`, `test_follow_up_as_echo_dot_assist` | texto, sem áudio |
| T06 Dois terminais | **aprovado** | `test_two_terminals_do_not_mix`, `test_origin_comes_from_assist` | câmeras sintéticas |
| T07 Origem ausente ou revogada | **aprovado** | `test_untrusted_origin_never_captures`, `test_credentials_are_separate`, `test_wrong_link_is_refused` | capturas contadas: zero |
| T08 Câmera inexistente ou desligada | **aprovado** | `test_missing_or_dead_camera`; `backend/tests/test_voice_routes.py` | falha simulada |
| T09 EMEET e celular | **aprovado com webcam simulada** | `check_panel.py` | webcam falsa do Chrome e largura de 390 px. Sem EMEET nem celular |
| T10 Privacidade local | **aprovado por spy HTTP; bloqueio de rede não executado** | `test_strict_local_has_no_external_call`, `test_ollama_failure_does_not_fall_back` | observa o transporte HTTP do Studio, não a rede do sistema |
| T11 Gemini simulado | **aprovado** | `test_gemini_simulated` | nenhuma chamada real |
| T12 Skill lenta, repetida e expirada | **aprovado** | `test_slow_repeated_and_expired`, `test_voice_timing`, `test_lambda.py` | tempo simulado |
| T13 Conteúdo adverso em imagem | **aprovado** | `test_text_in_image_runs_nothing` | resposta do modelo simulada |
| T14 HA e Sonoff | **entidade virtual aprovada; Sonoff não executado** | `test_virtual_entity`, `test_panel_only_tests_virtual_entities` | API do HA simulada |
| T15 Referência Gamer92000 | **caso adaptado aprovado; hardware não executado** | `test_follow_up_as_echo_dot_assist`, `test_failed_bridge_does_not_storm` | sem protocolo ESPHome nem áudio. Veja [REUSO.md](REUSO.md) |
| T16 Pacote final | **não executado** | — | o ZIP cabe ao Prompt B |

## Não executado

| Item | O que falta |
|---|---|
| Imagem Docker e Compose em execução | ligar o Docker Desktop, que pode reiniciar contêineres existentes. O `compose.ha.yaml` passou só em `config -q` |
| Gemini real | chave e autorização de custo |
| Hikvision e EMEET reais | IP, canal, credencial e autorização |
| Skill em um Echo | contas da Amazon e da AWS, túnel e autorização |
| Satélite, áudio, Whisper e Piper | aparelho e pipeline configurados |
| Sonoff | teste assistido de uma luz e uma rotina |
| YOLO | não avaliado |

## Medições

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
| Zero saída externa com bloqueio | atingida no spy HTTP |
| Zero ação duplicada | atingida com entidade virtual |
| Resposta inicial da ponte em até 4 s | espera interna de 3,4 s, coberta em teste. O p95 da rota da skill não foi medido |

## Ambientes de teste

`tests/run_wsl.sh` usa `~/dm11`, ou a pasta em `DM_VENVS`. Com o [uv](https://docs.astral.sh/uv/) no WSL, na raiz do projeto:

```bash
E=~/dm11
uv venv -p 3.12 $E/studio && uv pip install -p $E/studio/bin/python -r studio/requirements.txt
uv venv -p 3.12 $E/backend && uv pip install -p $E/backend/bin/python -r backend/tests/requirements.txt
uv venv -p 3.14 $E/ha && uv pip install -p $E/ha/bin/python -r tests/ha/requirements.txt
bash tests/run_wsl.sh
```

`pymicro-vad` e `pyspeex-noise` podem exigir um compilador C++. Aqui não havia `g++` e foi usado o `ziglang`, com um
adaptador. A receita acima, em ambiente novo e com `g++`, não foi executada por inteiro.

O painel roda no Windows porque o navegador no WSL exige uma biblioteca que depende de `sudo`:

```powershell
py -3.12 -m venv $env:TEMP\dm-painel
& $env:TEMP\dm-painel\Scripts\python -m pip install -r studio/requirements.txt playwright
& $env:TEMP\dm-painel\Scripts\python -B tests/panel/check_panel.py $env:TEMP\dm-telas
```
