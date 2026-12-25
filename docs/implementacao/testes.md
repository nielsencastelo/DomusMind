# Demonstração local e validação do painel

## Preparação em Windows com WSL2

Os comandos abaixo pressupõem os ambientes Python descritos em [VALIDACAO](../voice-1.1/VALIDACAO.md). O ambiente backend do WSL inclui as dependências de `backend/tests/requirements.txt`, inclusive pgserver. No Windows use Chrome e Python 3.11 com Playwright e as dependências do Studio. A instalação inicial de dependências requer rede. Os testes de câmera e voz usam mídia fictícia. O teste do painel não instala modelos de reconhecimento.

No PowerShell da raiz do checkout, gere um build **exclusivo de teste**. O endereço 17891 é interceptado pelo navegador e não exige serviço nessa porta. Não distribua este build para uso doméstico.

```powershell
Set-Location frontend
npm.cmd install --ignore-scripts --no-audit --no-fund
npm.cmd run contract
$env:NEXT_TELEMETRY_DISABLED="1"
$env:NEXT_PUBLIC_API_URL="http://127.0.0.1:17891"
$env:NEXT_PUBLIC_WS_URL="ws://127.0.0.1:17891"
npm.cmd run build
Set-Location ..
python -B tests/cx/check_browser.py
python -B tests/cx/check_browser.py --history
python -B tests/cx/check_home.py "$env:TEMP\dm-telas"
python -B tests/panel/check_panel.py "$env:TEMP\dm-painel"
```

No Ubuntu WSL, a partir do checkout, use a pasta do repositório principal como origem para a versão antiga caso esteja numa worktree Windows.

```bash
export DM_BASE_REPO=/mnt/d/Projetos/DomusMind
bash tests/run_wsl.sh && bash tests/upgrade_rollback.sh
bash tests/isolated_wsl.sh   # o mesmo, sem nenhuma rede externa
```

Se o build estiver em outra pasta, indique-a em `DM_FRONTEND`.

Os testes de tela abrem o Next em uma porta local e levam as chamadas ao FastAPI em um processo WSL. Com `--history` e em `check_home.py`, o banco é um
PostgreSQL temporário. O Home Assistant e o WebSocket do chat são simulados. Não validam o nginx nem o Docker.

## Resultados

Em 25/12/2026, Windows 11 com WSL2, tudo com dados sintéticos:

| Comando | Resultado |
|---|---|
| `tests/run_wsl.sh` | 17 de 17 suítes |
| `tests/isolated_wsl.sh`, sem rede externa | 17 de 17 suítes e reversão da 1.0 |
| `tests/cx/check_browser.py`, com e sem `--history` | passou em 1280 e 390 px |
| `tests/cx/check_home.py` | passou em 1280 e 390 px |
| `tests/panel/check_panel.py` | passou |

### Cenários obrigatórios

| Cenário | Evidência | Tipo |
|---|---|---|
| Novidades desligadas | `test_off_keeps_old_routes_open_and_new_ones_closed`, `test_off_never_contacts_the_source`, `test_nothing_is_read_without_consent` | integração simulada |
| Internet bloqueada | `isolated_wsl.sh` | integração simulada |
| Fonte duplicada, atrasada ou fora do ar | `test_duplicate_revision_late_and_false_positive`, `test_source_offline` | integração simulada |
| Horário de fronteira | `test_boundaries_and_pages`; tela às 13h15 de Fortaleza | integração simulada |
| Comando dentro de imagem ou descrição | `test_text_seen_by_the_camera_never_controls_anything` | integração simulada |
| Pessoa errada ou terminal revogado | `test_two_people_and_a_shared_terminal`, `check_home.py`, `check_browser.py --history` (duas casas) | integração simulada |
| Memória corrigida ou apagada | `test_changed_or_erased_leaves_no_trace` | integração simulada |
| Rostos: desligado, desconhecido, sem autorização, apagado, Gemini e ação | `studio/test_faces.py` | motor simulado; modelos reais em [rostos](../rostos/decisoes.md) |
| Vozes: desligado, desconhecido, sem autorização, apagada, Gemini e ação | `studio/test_speakers.py` | motor simulado; modelo real em [vozes](../vozes/decisoes.md) |
| Sugestão aprovada duas vezes | `test_dawn_proposal_from_simulation_to_export`, `check_home.py` | integração simulada |
| Reversão | `test_migration.py`, `upgrade_rollback.sh` | bancos e servidores reais, dados sintéticos |

Nenhum cenário foi executado com serviço ou aparelho real da casa.

## Roteiro de cinco minutos

Rode `python -B tests/cx/check_home.py PASTA` e `check_browser.py --history` antes. As capturas ficam em PASTA e tudo é fictício.

1. **Entrada.** Mostre a conta, o histórico desligado e a diferença entre o token do Studio e a conta da Platform.
2. **Histórico.** Pergunta das 12h às 14h de Fortaleza: um gato às 13h15, aviso de cobertura parcial e nada da outra casa.
3. **Memória.** Guarde, corrija e apague um fato. Entre com a outra pessoa e mostre que ele não aparece.
4. **Sugestões e avisos.** Simule, aprove e exporte. Aponte "nenhum aparelho foi acionado" e a prévia do aviso.
5. **Rostos e voz.** No Studio, a [autorização e a exclusão](../rostos/uso.md). No chat, o provedor usado e a reconexão. Não use fotos reais.

## Testes físicos pendentes

Use somente um ambiente de teste autorizado e dispositivos simulados para qualquer ação. Registre versões, modelo, hardware e rede. Faça três aquecimentos e depois 20 repetições por caminho. Cronometre do fim da fala ao início do som e anote mediana, p95, erros, RAM e, se disponível, VRAM com voz e visão simultâneas.

- **Alexa convencional** depende da internet da Amazon. Em uma skill de teste, valide a invocação e uma pergunta de leitura. Confira o provedor. Interrompa a resposta e teste a indisponibilidade da conexão só na rede de teste. Verifique a recuperação sem repetir comandos.
- **Assist local** exige terminal já configurado com reconhecimento, modelo e síntese locais. Verifique microfone, alto-falante e interrupção. Repita sem acesso à internet e confira o provedor. Revogue só o terminal descartável e confirme recusa de uma nova pergunta e ausência de histórico.
- **Interrupção e ruído** — Fale durante a resposta e teste com TV ligada. Silêncio não pode gerar comando.
- **Histórico e avisos** — Com um Frigate e um Home Assistant de teste, confira horário, cobertura ao desligar a câmera e o aviso de luz ligada.
- **Vozes** — Cadastre duas pessoas que autorizaram, de preferência parentes. Teste perto, longe, com TV e com uma gravação tocada no celular.
- **Rostos** — Com pessoas que autorizaram, em luz boa e ruim. Nunca autorize uma ação com base no rosto.
