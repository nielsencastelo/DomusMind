# Alexa via KingHost

> Prefer Docker, on a VPS or on this computer? See [docker.md](docker.md).
>
> Just want to set it up and use it? Start with the [Alexa guide](../alexa/README.md), which points to the steps on this page at the right time.

A small Django site receives the Alexa skill and exchanges text with the home computer. It replaces AWS Lambda and the Cloudflare tunnel. Authority: tests > code > documentation.

**Status on December 24, 2026:** tested with a simulated Amazon, with the real Ollama, and with the KingHost installation reproduced in WSL. **It has not been published yet**, and no Echo was used.

```mermaid
flowchart LR
    A["Echo"] --> B["Amazon"] --> C["Website at nazaap.com"]
    D["Agent in Docker at home"] -- "polls and replies" --> C
    D --> E["Studio"] --> F["Ollama and cameras"]
```

The home computer is the one that connects to the site: there is no open port at home. The question and the answer pass through the site, as text. Photos, camera passwords, and AI keys never leave the home.

| Document | Content |
|--------|--------|
| [nao-quebrar.md](nao-quebrar.md) | Invariants; read before making changes |
| [docker.md](docker.md) | Bridge in container: on this computer or on a VPS |
| [decisoes.md](decisoes.md) | Design rationale |

| Code | Role |
|-----|------|
| `kinghost/domus/` | Site, goes to `apps_wsgi/domus` |
| `kinghost/domus.wsgi` | Apache entry point, goes to `apps_wsgi/` |
| `studio/relay_agent.py`, `studio/compose.kinghost.yaml` | Home agent |
| `tests/kinghost/` | Tests; does not go to the server |

# Publishing, step by step

First, get Studio working in the dashboard, with a model selected and the voice bridge enabled.

## 1. Create the skill

On the [Alexa Console](https://developer.amazon.com/alexa/console/ask), using the **same account as your Echo**:

1. Create a **Custom Skill** in Brazilian Portuguese, with self-hosting ("Provision your own").
2. In the **JSON Editor**, paste [pt-BR.json](../../studio/integrations/pt-BR.json), save, and build.
3. Copy the **Skill ID**, which starts with `amzn1.ask.skill.`.

## 2. Create the application on KingHost

On the KingHost dashboard, create a Python application named **`domus`**, as was done for `nazaapp` and `lagoanova`. This creates `apps_wsgi/domus.wsgi` and defines the address. This guide assumes `https://nazaap.com/domus/`. If the dashboard uses a different address, update it in the following steps.

## 3. Transfer files via FTP

| From project | To KingHost |
|------------|------------|
| folder `kinghost/domus` | `/home/nazaap/apps_wsgi/domus` |
| `kinghost/domus.wsgi` | `/home/nazaap/apps_wsgi/domus.wsgi`, replacing the one created by the dashboard |

Do not modify files from other systems.

## 4. Install via SSH

Python 3.8 or newer is required. Check with `python3 --version`.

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

If `virtualenv` is missing: `pip install virtualenv --user`. The `criar_env.py` script shows a line `RELAY_TOKEN=...`. **This is a password**: copy it only for step 6.

If the address is not `nazaap.com`, adjust `DOMUS_HOSTS` in the `.env` file created.

## 5. Start the site

The systems share the same Apache. Restart **one by one**, with 15 seconds between each:

```bash
touch /home/nazaap/apps_wsgi/domus.wsgi
```

Open `https://nazaap.com/domus/`. You should see **"Domus no ar." (Domus is online)**. Also check that `nazaap.com` still works normally. Add `"domus"` to the `APPS` list in your `restart_apps.sh`.

## 6. Connect the home computer

In `studio/.env`, add:

```env
RELAY_URL=https://nazaap.com/domus
RELAY_TOKEN=o_valor_do_passo_4
```

Run `./INICIAR.ps1` or `bash iniciar.sh`. With `RELAY_URL` filled, they also start the agent. To verify, in the `studio` folder:

```powershell
docker compose -f compose.yaml -f compose.kinghost.yaml logs relay
```

The log should show `Site: conectado`. The dashboard shows the same in **Help** and **Diagnostics**. If using `docker compose` manually, always include both files.

## 7. Point the skill to the site

On the Alexa Console, in **Endpoint**:

1. Choose **HTTPS** and enter `https://nazaap.com/domus/alexa/`, **with the trailing slash**.
2. For the certificate type, select the trusted authority option ("trusted certificate authority").
3. Save. In **Test**, choose **Development**. Do not publish to the store.

## 8. Authorize the Echo

1. Say "Alexa, abrir Central Domus". It should respond that the device is not authorized.
2. On the server, with the environment activated and in the `domus` folder:

   ```bash
   python manage.py aparelhos
   python manage.py aparelhos --autorizar CODIGO_DE_64_CARACTERES
   ```

3. In the Studio dashboard, under **Terminals**, register the same code, type **Original Echo (skill)**, and select the camera.
4. Say "Alexa, abrir Central Domus" again, then "pergunte quanto é sete vezes oito".

The console simulator has a different code and requires its own authorization.

# Problems

| Symptom | What to check |
|--------|---------------|
| Error 500 on the site | error log in the KingHost dashboard; `.env`, `pip install`, and the path in `domus.wsgi` |
| "Bad Request (400)" page | `DOMUS_HOSTS` missing the actual address used |
| "unable to open" or "readonly database" | write permissions on `domus/dados` |
| "no such table" | `python manage.py migrate` was not run |
| Another site went down after the restart | `touch` its `.wsgi` file, waiting 15 seconds |
| Agent log: `RELAY_TOKEN recusado` | token value differs from the `.env` file of the site |
| Agent log: `sem contato (404)` | `RELAY_URL` differs from the site's address |
| Alexa: problem with the skill's response | address with trailing slash; correct server time; "Pedido recusado" (request refused) in the site log |
| Alexa: "computador desligado" (computer turned off) | agent stopped; see step 6 |
| Alexa: "não autorizou este pedido" (did not authorize this request) | registration and permissions in **Terminals** |

# Consumption and Privacy

- When idle, the agent polls the site every 3 seconds, about 29,000 lightweight requests per day. During the 2 minutes after an utterance, it polls every 0.4 seconds. If KingHost complains, increase `LENTO` in `ponte/views.py`; values above 5 delay the first response.
- Each utterance occupies a server process for up to 5.5 seconds.
- Questions and answers are deleted after 2 minutes, on the agent's next poll.
- The site stores only device codes and last access time.

# Shutdown

1. In the Alexa console, under **Test**, select **Off**.
2. In the `studio` folder: `docker compose -f compose.yaml -f compose.kinghost.yaml rm -sf relay`.
3. In the KingHost dashboard, remove only the `domus` application. It uses nothing from the other systems.
