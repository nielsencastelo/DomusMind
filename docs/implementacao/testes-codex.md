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
python -B tests/panel/check_panel.py "$env:TEMP\dm-cx7-painel"
```

No Ubuntu WSL, a partir do checkout, use a pasta do repositório principal como origem para a versão antiga caso esteja numa worktree Windows.

```bash
export DM_BASE_REPO=/mnt/d/Projetos/DomusMind
bash tests/run_wsl.sh && bash tests/upgrade_rollback.sh
```

O teste da Platform inicia o Next em uma porta efêmera de loopback e encaminha as requisições de autenticação para o FastAPI via ASGI em um processo WSL isolado. O SQLite existe só em memória. O teste controla o relógio do navegador. Saúde, WebSocket e respostas de eventos habilitados são simulados. Não valida o proxy HTTP de produção nem o Docker. Em uso normal, configure as origens e habilite o acesso conforme o [guia de contas](../acesso/README.md). Sem autenticação a Platform mantém as telas antigas, sem histórico público.

## Roteiro de cinco minutos

1. **Minuto 1** — Mostre a entrada no navegador e a diferença entre a sessão administrativa do Studio e uma conta da Platform. Confira o cenário de histórico desligado em `check_browser.py`.
2. **Minuto 2** — Abra o exemplo `eventos.exemplo.json`. Confira o intervalo de 12h a 14h de Fortaleza, em 25/12/2026, com fim exclusivo. A consulta usa 15h a 17h UTC.
3. **Minuto 3** — Mostre a pergunta do exemplo no teste do chat. A resposta simulada sinaliza cobertura parcial. Expanda a evidência do gato às 13h15 com Enter. Compare vazio completo, cobertura incerta e falha de serviço.
4. **Minuto 4** — Mostre a interrupção do WebSocket e a reconexão mediante outra pergunta. Ao sair ou perder o cookie, confira que os dados deixam de aparecer.
5. **Minuto 5** — Confira a saída do teste do Studio e as capturas em pasta temporária. Mostre a [sequência de consentimento](../rostos/uso.md), recusa, descarte e exclusão. Não use fotos reais na demonstração.

## Testes físicos pendentes

Use somente um ambiente de teste autorizado e dispositivos simulados para qualquer ação. Registre versões, modelo, hardware e rede. Faça três aquecimentos e depois 20 repetições por caminho. Cronometre do fim da fala ao início do som e anote mediana, p95, erros, RAM e, se disponível, VRAM com voz e visão simultâneas.

- **Alexa convencional** depende da internet da Amazon. Em uma skill de teste, valide a invocação e uma pergunta de leitura. Confira o provedor. Interrompa a resposta e teste a indisponibilidade da conexão só na rede de teste. Verifique a recuperação sem repetir comandos.
- **Assist local** exige terminal já configurado com reconhecimento, modelo e síntese locais. Verifique microfone, alto-falante e interrupção. Repita sem acesso à internet e confira o provedor. Revogue só o terminal descartável e confirme recusa de uma nova pergunta e ausência de histórico.
- **Privacidade** — Uma segunda casa com dados distintos deve ficar ausente de toda a resposta HTTP e do DOM. Falta a implementação de eventos habilitados para executar esse caso. Nunca autorize uma ação com base no reconhecimento facial.
