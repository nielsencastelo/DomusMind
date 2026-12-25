# Registro · interface

## Preparação · 25/12/2026

- Base `46bef81ed7c9d3abefc24ec42f425b3064cff683`.
- A base tem Studio e Platform independentes. Não havia contrato de eventos nem workflow de CI. Nenhuma API nova foi presumida.
- Windows, Node 24.18.0 e npm 11.16.0. Em frontend, `npm.cmd install --ignore-scripts --no-package-lock --no-audit --no-fund` e `npm.cmd run build` geraram 18 páginas com Next 15.0.4. npm avisou sobre essa versão. O cache do webpack emitiu avisos de snapshot.
- Ubuntu 24.04.1 WSL, Python 3.12.3 no Studio e backend, 3.14.11 no HA e 3.9.25 na ponte. Na worktree Windows, exporte `DM_BASE_REPO=/mnt/d/Projetos/DomusMind` para ler o commit 1.0. `bash tests/isolated_wsl.sh` passou em 95 testes (59 Studio, 13 HA, 14 ponte e 9 backend) e 6 verificações de atualização e reversão. Rede somente loopback. `bash tests/kinghost/implantacao.sh` passou em pasta temporária.
- Chrome com Playwright e mídia fictícia. `python -B tests/panel/check_panel.py <diretório temporário>` passou em 1280 e 390 px, incluindo PT, EN e ES. O servidor agora reserva uma porta local livre antes de abrir o navegador.
- `tests/cx/sources.py` expõe simuladores de câmera, modelo, HA e fonte de eventos em loopback. Preserva duplicatas para testar o consumidor, permite atraso e falhas, registra e recusa escritas. `~/dm11/backend/bin/python -B -m unittest discover -s tests/cx` passou nos três testes de transporte. Nenhum aparelho físico.
- Sem mudança de autorização ou retenção. Reversão da 1.0 testada com dados sintéticos. A latência da aplicação integrada ainda depende da API do servidor.

## Telas da Platform · 25/12/2026

- **Telas:** Histórico, Memória, Sugestões e avisos, Acessos e Chat (provedor usado, estados de voz e avatar). Português, inglês e espanhol.
- **Testes:** `check_browser.py`, com e sem `--history`, e `check_home.py`, em 1280 e 390 px, no Chrome com o build de produção e o backend real em PostgreSQL temporário. Resultados em [testes.md](testes.md#resultados).
- **Corrigido no caminho:** em 390 px, a tela de sugestões ficava mais larga que o celular.
- **Reversão:** a versão anterior do frontend ignora as rotas novas.

### Mapa anterior da Platform

A navegação cobre `/`, `/chat`, `/vision`, `/lab`, `/devices`, `/memory`, `/settings` e ajustes de agentes, áudio, embeddings, LLM, teste de LLM, cômodos, sistema e visão. O Studio abre separadamente em 8787. O hook useI18n usa dicionários PT/EN/ES, mas há mensagens em português fixo. A barra móvel oferece ícones, sem o seletor de idioma do desktop. A fonte Google faz requisições externas. O cliente fetch usa no-store, sem identidade verificada. O Zustand persiste o idioma. O chat usa UUID de sessão e WebSocket, deixa pendência ao desconectar e não encerra o socket ao sair. A memória exibe vazio também ao falhar e o botão de recarregar não tem nome acessível. A visão inicia busca de câmeras e abre o primeiro fluxo ao entrar. O histórico não deve herdar essas ativações automáticas.
