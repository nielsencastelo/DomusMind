# Arquitetura

| Arquivo | Papel |
|---|---|
| `studio/server.py` | Entrada. Dois apps FastAPI no mesmo processo: `app` (painel) e `voice` (ponte) |
| `studio/models.py` | Configuração, câmeras, terminais e entidades, com validação |
| `studio/store.py` | `settings.bin` cifrado, escrita atômica e migração da 1.0 |
| `studio/policy.py` | Escolha de rota, câmera e alvo por regras; sem rede e sem modelo |
| `studio/idiomas.py` | Ordens e respostas sobre aparelhos em inglês e espanhol |
| `studio/web/i18n.js` | Textos do painel nos três idiomas |
| `studio/tasks.py` | Tarefas da v2 em RAM: repetição, limites, expiração e cancelamento |
| `studio/recall.py`, `bank.py`, `meaning.py` | [Memória](../lembrar/README.md): regras, PostgreSQL e busca por sentido |
| `studio/web/` | Painel sem etapa de build |
| `studio/testkit.py` | Rede, câmera e Ollama simulados para os testes |
| `custom_components/domusmind/` | Agente de conversa do Home Assistant; cliente da v2 |
| `studio/integrations/` | Lambda, modelo da skill e YAML alternativo; usam a v1 |

## Pedido na v2

1. `adapter` confere o token e diz quem chama.
2. `find_terminal` confere a origem com o cadastro.
3. `tasks.Jobs` reconhece repetição ou cria a tarefa.
4. `policy.decide` escolhe entre perguntar, consultar câmera, ler estado, acionar ou recusar.
5. Só então `respond` captura, chama o modelo ou fala com o Home Assistant.

`POST /relay`, na ponte, recebe o estado do agente da Alexa. `GET /alexa/setup`, no painel, junta as etapas para a tela Ajuda.

Toda saída HTTP passa por `server.py:request`, que aplica o modo local estrito.

## Configuração

`.env`: `ADMIN_TOKEN`, `VOICE_TOKEN`, `STORAGE_KEY`, `ASSIST_TOKEN` (opcional), `OLLAMA_URL`, `DOMUS_URL`, `HA_URL` e `DB_PASSWORD`. O restante fica
cifrado no volume e é editado no painel. `compose.ha.yaml` acrescenta a rede do Home Assistant.

## Rodar no WSL, sem Docker

Para testes. No PowerShell, na raiz: `.\RODAR-WSL.ps1`. Para desligar: `.\RODAR-WSL.ps1 -Parar`. Exige Python no Windows.

| Parte | Papel |
|---|---|
| `scripts/studio_wsl.sh` | Inicia o Studio no WSL com as chaves de `studio/.env` |
| `scripts/ponte_wsl.py` | Leva o WSL ao Ollama, que só escuta em `127.0.0.1` do Windows. Abre só na rede interna do WSL |

- A memória usa o contêiner `db` do Docker, na porta 5433, o mesmo nos dois modos. Sem Docker, o Studio abre sem memória.
- Os outros dados ficam em `~/.local/share/domusmind`, no WSL, separados dos do Docker. Configurações e cadastros não passam de um para o outro.
- Registros em `%LOCALAPPDATA%\DomusMind`. O Studio do Docker e o do WSL usam a mesma porta: ligue um por vez.
- Use `http://127.0.0.1:8787`. Com `localhost`, o Windows tenta IPv6 antes e cada acesso pode demorar 2 s.
