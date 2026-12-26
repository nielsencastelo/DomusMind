# Casa: luzes e tomadas sem abrir o Home Assistant

A tela **Automação** do Studio liga, conecta e configura o Home Assistant pela pessoa.

Autoridade: testes > código > documentação.

| Documento | Para quê |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | **Leia antes de mexer** |
| [decisoes.md](decisoes.md) | Por que é assim, limites e pendências |
| [../studio/aparelhos.md](../studio/aparelhos.md) | Uso, frases e problemas |

| Código | Papel |
|---|---|
| `studio/house.py` | Conversa com o Home Assistant: conta, acesso, aparelhos e integrações |
| `studio/radar.py` | Aparelhos que se anunciam na rede |
| `studio/server.py` | Rotas `/ha` |
| `studio/web/house.js`, `ha-return.*` | Tela e volta da entrada |
| `scripts/ponte_wsl.py` | Ajudante do Windows: rede, Ollama e Docker |

## Os três passos

| Passo | O que a pessoa faz | O que o Domus faz |
|---|---|---|
| 1. Ligar | Clica em **Ligar para mim** | Abre o Docker Desktop e sobe só o Home Assistant |
| 1. Conectar, instalação nova | Escolhe nome, usuário e senha | Cria a conta de dono, conclui os primeiros passos e gera o acesso |
| 1. Conectar, instalação existente | Entra na página do próprio Home Assistant | Gera o acesso. Ninguém copia token |
| 2. Aparelhos | Confere e clica em **Autorizar os marcados** | Traz nome e cômodo, e libera ligar e desligar |
| 3. Adicionar | Escolhe um aparelho achado ou a marca, e responde às perguntas | Mostra aqui as etapas da integração, no idioma do painel |

Marcas que exigem entrar no site delas, ou telas que o painel não sabe desenhar, abrem a página do Home Assistant naquele ponto.

## Onde cada parte funciona

| Execução | Ligar para mim | Procurar na rede |
|---|---|---|
| `RODAR-WSL.ps1` | sim | sim |
| Docker no Windows | mostra o comando | não: o Docker não enxerga a rede da casa |
| Studio direto no Linux | mostra o comando | sim |

## Rotas

Todas no painel, com o `ADMIN_TOKEN`, exceto `GET /ha/return`, que é só uma página. Erros com `detail` e `code`.

`GET /ha/status` (`off`, `new`, `login`, `ready`) · `POST /ha/start`, `/ha/address`, `/ha/setup`, `/ha/login`, `/ha/connect` · `GET /ha/devices`,
`/ha/radar` · `POST /ha/authorize` · `/ha/flows` e `/ha/flows/{id}`.

## Testar

```bash
E=~/dm11/casa; ~/dm11/uv venv -p 3.14 $E && ~/dm11/uv pip install -p $E/bin/python homeassistant==2026.12.3 home-assistant-frontend==20261125.7
~/dm11/studio/bin/python tests/ha/check_house.py      # WSL: Home Assistant real, novo e temporário
```

No Windows: `python -B tests/panel/check_house.py PASTA`. Na primeira execução, o Home Assistant pode baixar outras dependências.
