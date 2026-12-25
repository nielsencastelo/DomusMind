# Alexa pela KingHost

> Prefere Docker, na VPS ou neste computador? Veja [docker.md](docker.md).
>
> Quer só configurar e usar? Comece pelo [guia da Alexa](../alexa/README.md), que chama os passos desta página na hora certa.

Um site pequeno em Django recebe a skill da Alexa e troca texto com o computador de casa. Substitui a AWS Lambda e o túnel da
Cloudflare. Autoridade: testes > código > documentação.

**Situação em 24/12/2026:** testado com uma Amazon simulada, com o Ollama real e com a instalação da KingHost refeita no WSL. **Ainda não foi
publicado**, e nenhum Echo foi usado.

```mermaid
flowchart LR
    A["Echo"] --> B["Amazon"] --> C["Site em nazaap.com"]
    D["Agente no Docker de casa"] -- "busca e responde" --> C
    D --> E["Studio"] --> F["Ollama e câmeras"]
```

O computador de casa é quem se conecta ao site: não há porta aberta em casa. Passam pelo site a pergunta e a resposta, em
texto. Fotos, senha da câmera e chaves de IA não saem de casa.

| Documento | Conteúdo |
|---|---|
| [nao-quebrar.md](nao-quebrar.md) | Invariantes; ler antes de mexer |
| [docker.md](docker.md) | Ponte em contêiner: neste computador ou na VPS |
| [decisoes.md](decisoes.md) | Por que é assim |

| Código | Papel |
|---|---|
| `kinghost/domus/` | site, vai para `apps_wsgi/domus` |
| `kinghost/domus.wsgi` | entrada do Apache, vai para `apps_wsgi/` |
| `studio/relay_agent.py`, `studio/compose.kinghost.yaml` | agente de casa |
| `tests/kinghost/` | testes; não vai para o servidor |

# Publicar, passo a passo

Antes, deixe o Studio funcionando no painel, com um modelo escolhido e a ponte de voz ativada.

## 1. Criar a skill

No [console da Alexa](https://developer.amazon.com/alexa/console/ask), com a **mesma conta do Echo**:

1. Crie uma skill **Custom**, em português do Brasil, com hospedagem própria ("Provision your own").
2. Em **JSON Editor**, cole [pt-BR.json](../../studio/integrations/pt-BR.json), salve e faça o Build.
3. Copie o **Skill ID**, que começa com `amzn1.ask.skill.`.

## 2. Criar a aplicação na KingHost

No painel da KingHost, crie uma aplicação Python chamada **`domus`**, como foi feito para `nazaapp` e `lagoanova`. Isso cria
`apps_wsgi/domus.wsgi` e define o endereço. Este guia supõe `https://nazaap.com/domus/`. Se o painel usar outro, troque-o nos
passos seguintes.

## 3. Enviar os arquivos por FTP

| Do projeto | Para a KingHost |
|---|---|
| pasta `kinghost/domus` | `/home/nazaap/apps_wsgi/domus` |
| `kinghost/domus.wsgi` | `/home/nazaap/apps_wsgi/domus.wsgi`, no lugar do criado pelo painel |

Não altere os arquivos dos outros sistemas.

## 4. Instalar, por SSH

É preciso Python 3.8 ou mais recente. Confira com `python3 --version`.

```bash
cd /home/nazaap/apps_wsgi
python3 -m virtualenv env_domus
source env_domus/bin/activate
cd domus
pip install -r requirements.txt
python criar_env.py amzn1.ask.skill.COLE_O_SEU_ID
python manage.py migrate
python manage.py check
```

Se faltar o `virtualenv`: `pip install virtualenv --user`. O `criar_env.py` mostra uma linha `RELAY_TOKEN=...`. **É uma senha**:
copie-a só para o passo 6.

Se o endereço não for `nazaap.com`, ajuste `DOMUS_HOSTS` no `.env` criado.

## 5. Ligar o site

Os sistemas dividem o mesmo Apache. Reinicie **um por vez**, com 15 segundos entre eles:

```bash
touch /home/nazaap/apps_wsgi/domus.wsgi
```

Abra `https://nazaap.com/domus/`. Deve aparecer **"Domus no ar."**. Confira também se o `nazaap.com` continua normal. Inclua
`"domus"` na lista `APPS` do seu `restart_apps.sh`.

## 6. Ligar o computador de casa

Em `studio/.env`, acrescente:

```env
RELAY_URL=https://nazaap.com/domus
RELAY_TOKEN=o_valor_do_passo_4
```

Execute `./INICIAR.ps1` ou `bash iniciar.sh`. Com `RELAY_URL` preenchido, eles ligam também o agente. Para conferir, na pasta
`studio`:

```powershell
docker compose -f compose.yaml -f compose.kinghost.yaml logs relay
```

O log deve mostrar `Site: conectado`. O painel mostra o mesmo em **Ajuda** e em **Diagnóstico**. Se usar `docker compose` à mão,
inclua sempre os dois arquivos.

## 7. Apontar a skill para o site

No console da Alexa, em **Endpoint**:

1. Escolha **HTTPS** e informe `https://nazaap.com/domus/alexa/`, **com a barra no final**.
2. No tipo de certificado, escolha o de autoridade confiável ("trusted certificate authority").
3. Salve. Em **Test**, escolha **Development**. Não publique na loja.

## 8. Autorizar o Echo

1. Diga "Alexa, abrir Central Domus". Ela deve responder que o aparelho não foi autorizado.
2. No servidor, com o ambiente ativado e na pasta `domus`:

   ```bash
   python manage.py aparelhos
   python manage.py aparelhos --autorizar CODIGO_DE_64_CARACTERES
   ```

3. No painel do Studio, em **Terminais**, cadastre o mesmo código, tipo "Echo original (skill)", e escolha a câmera.
4. Diga de novo "Alexa, abrir Central Domus" e depois "pergunte quanto é sete vezes oito".

O simulador do console tem outro código e precisa de autorização própria.

# Problemas

| Sintoma | O que verificar |
|---|---|
| Erro 500 no site | log de erros no painel; `.env`, `pip install` e o caminho em `domus.wsgi` |
| Página "Bad Request (400)" | `DOMUS_HOSTS` sem o endereço usado |
| "unable to open" ou "readonly database" | permissão de escrita em `domus/dados` |
| "no such table" | faltou `python manage.py migrate` |
| Outro site caiu após o reinício | `touch` no `.wsgi` dele, esperando 15 segundos |
| Log do agente: `RELAY_TOKEN recusado` | valor diferente do `.env` do site |
| Log do agente: `sem contato (404)` | `RELAY_URL` diferente do endereço do site |
| Alexa: problema com a resposta da skill | endereço com a barra final; hora do servidor certa; "Pedido recusado" no log do site |
| Alexa: "computador desligado" | agente parado; veja o passo 6 |
| Alexa: "não autorizou este pedido" | cadastro e permissões em **Terminais** |

# Consumo e privacidade

- Parado, o agente consulta o site a cada 3 segundos, cerca de 29 mil acessos leves por dia. Nos 2 minutos após uma fala, a cada
  0,4 segundo. Se a KingHost reclamar, aumente `LENTO` em `ponte/views.py`; valores acima de 5 atrasam a primeira resposta.
- Cada fala ocupa um processo do servidor por até 5,5 segundos.
- Perguntas e respostas são apagadas após 2 minutos, na consulta seguinte do agente.
- O site guarda só o código dos aparelhos e o último acesso.

# Desligar

1. No console da Alexa, em **Test**, escolha **Off**.
2. Na pasta `studio`: `docker compose -f compose.yaml -f compose.kinghost.yaml rm -sf relay`.
3. No painel da KingHost, remova só a aplicação `domus`. Nada dos outros sistemas é usado por ela.
