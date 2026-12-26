# Demonstração local e validação do painel

## Preparação em Windows com WSL2

Ambientes Python: [VALIDACAO](../voice-1.1/VALIDACAO.md). No Windows, use Chrome e Python 3.11 com Playwright e as dependências do Studio. Câmera e voz são fictícias.

```powershell
# desktop ou celular; telas, rotinas ou pessoas. As partes podem rodar ao mesmo tempo.
python -B tests/panel/check_panel.py "$env:TEMP\dm-painel" desktop telas
python -B tests/panel/check_house.py "$env:TEMP\dm-casa"
```

No WSL:

```bash
export DM_BASE_REPO=/mnt/d/Projetos/DomusMind
bash tests/run_wsl.sh && bash tests/upgrade_rollback.sh
bash tests/isolated_wsl.sh   # o mesmo, sem nenhuma rede externa
```

## Resultados

Em 25/12/2026, Windows 11 com WSL2, tudo com dados sintéticos:

| Comando | Resultado |
|---|---|
| `tests/run_wsl.sh` | 17 de 17 suítes |
| `tests/isolated_wsl.sh`, sem rede externa | 17 de 17 suítes e reversão da 1.0 |
| `tests/panel/check_panel.py` | passou |

### Cenários obrigatórios

| Cenário | Evidência | Tipo |
|---|---|---|
| Novidades desligadas | `test_off_keeps_old_routes_open_and_new_ones_closed`, `test_off_never_contacts_the_source`, `test_nothing_is_read_without_consent` | integração simulada |
| Internet bloqueada | `isolated_wsl.sh` | integração simulada |
| Fonte duplicada, atrasada ou fora do ar | `test_duplicate_revision_late_and_false_positive`, `test_source_offline` | integração simulada |
| Horário de fronteira | `test_boundaries_and_pages`; tela às 13h15 de Fortaleza | integração simulada |
| Comando dentro de imagem ou descrição | `test_text_seen_by_the_camera_never_controls_anything` | integração simulada |
| Memória corrigida ou apagada | `test_changed_or_erased_leaves_no_trace` | integração simulada |
| Rostos: desligado, desconhecido, sem autorização, apagado, Gemini e ação | `studio/test_faces.py` | motor simulado; modelos reais em [rostos](../rostos/decisoes.md) |
| Vozes: desligado, desconhecido, sem autorização, apagada, Gemini e ação | `studio/test_speakers.py` | motor simulado; modelo real em [vozes](../vozes/decisoes.md) |
| Reversão | `test_migration.py`, `upgrade_rollback.sh` | bancos e servidores reais, dados sintéticos |

Nenhum cenário foi executado com serviço ou aparelho real da casa.

## Testes físicos pendentes

Use somente um ambiente de teste autorizado e dispositivos simulados para qualquer ação. Registre versões, modelo, hardware e rede. Faça três aquecimentos e depois 20 repetições por caminho. Cronometre do fim da fala ao início do som e anote mediana, p95, erros, RAM e, se disponível, VRAM com voz e visão simultâneas.

- **Alexa convencional** depende da internet da Amazon. Em uma skill de teste, valide a invocação e uma pergunta de leitura. Confira o provedor. Interrompa a resposta e teste a indisponibilidade da conexão só na rede de teste. Verifique a recuperação sem repetir comandos.
- **Assist local** exige terminal já configurado com reconhecimento, modelo e síntese locais. Verifique microfone, alto-falante e interrupção. Repita sem acesso à internet e confira o provedor. Revogue só o terminal descartável e confirme recusa de uma nova pergunta e ausência de histórico.
- **Interrupção e ruído** — Fale durante a resposta e teste com TV ligada. Silêncio não pode gerar comando.
- **Vozes** — Cadastre duas pessoas que autorizaram, de preferência parentes. Teste perto, longe, com TV e com uma gravação tocada no celular.
- **Rostos** — Com pessoas que autorizaram, em luz boa e ruim. Nunca autorize uma ação com base no rosto.
