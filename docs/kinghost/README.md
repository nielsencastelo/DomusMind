# Alexa via KingHost

> Prefers Docker, on a VPS, or on this computer? See [docker.md](docker.md).
> Want just to set up and use? Start with the [Alexa guide](../alexa/README.md), which references the steps on this page at the right time.

A small Django site receives the Alexa skill and exchanges text with the home computer. Replaces AWS Lambda and Cloudflare tunnel. Authority: tests > code > documentation.

The integration has not been published yet.

```mermaid
flowchart LR
    A["Echo"] --> B["Amazon"] --> C["Website at nazaap.com"]
    D["Agent in Docker at home"] -- "polls and replies" --> C
    D --> E["Studio"] --> F["Ollama and cameras"]
```

The home computer connects to the site: there is no open port at home. Questions and answers pass through the site in text. Photos, camera passwords, and AI keys never leave the home network.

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

First, ensure Studio is running on the dashboard with a model selected and voice bridge enabled.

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

Open `https://nazaap.com/domus/`. You should see **"Domus no ar." (Domus is online)**. Also verify that `nazaap.com` remains functional. Include `"domus"` in your `APPS` `restart_apps.sh` list.

## 6. Start the home computer

In `studio/.env`, add:

```env
RELAY_URL=https://nazaap.com/domus
RELAY_TOKEN=o_valor_do_passo_4
```

Run `./INICIAR.ps1` or `bash iniciar.sh`. With `RELAY_URL` filled, they also start the agent. To verify, in the `studio` folder:

```powershell
docker compose -f compose.yaml -f compose.kinghost.yaml logs relay
```

The log should show `Site: conectado`. The dashboard displays this in **Help** and **Diagnosis**. If using `docker compose` manually, always include both configuration files.

## 7. Point the skill to the site

On the Alexa Console, in **Endpoint**:

1. Choose **HTTPS** and enter `https://nazaap.com/domus/alexa/`, **with the trailing slash**.
2. For certificate type, select a trusted certificate authority ("trusted certificate authority").
3. Save. In **Test**, choose **Development**. Do not publish to the store.

## 8. Authorize the Echo

1. Say "Alexa, abrir Central Domus". It should respond that the device is not authorized.
2. On the server, with the environment activated and in the `domus` folder:

   ```bash
   python manage.py aparelhos
   python manage.py aparelhos --autorizar CODIGO_DE_64_CARACTERES
   ```

3. In the Studio dashboard, under **Terminals**, register the same code, type "Echo original (skill)", and select the camera.
4. Say "Alexa, abrir Central Domus" again, then "pergunte quanto é sete vezes oito".

The console simulator has a different code and requires its own authorization.

# Issues

| Symptom | What to check |
|--------|---------------|
| Error 500 on the site | error logs in the dashboard; `.env`, `pip install`, and path in `domus.wsgi` |
| "Bad Request (400)" page | `DOMUS_HOSTS` missing the actual address used |
| "unable to open" or "readonly database" | write permissions on `domus/dados` |
| "no such table" | `python manage.py migrate` was not run |
| Another site crashes after restart | `touch` on its `.wsgi` file, wait 15 seconds |
| Agent log: `RELAY_TOKEN recusado` | token value differs from the `.env` file of the site |
| Agent log: `sem contato (404)` | `RELAY_URL` differs from the site's address |
| Alexa: issue with skill response | address with trailing slash; server time correct; "Request rejected" in site logs |
| Alexa: "device turned off" | agent is stopped; see step 6 |
| Alexa: "did not authorize this request" | enrollment and permissions in **Terminals** |

# Consumption and Privacy

- When idle, the agent polls the site every 3 seconds, resulting in approximately 29,000 lightweight requests per day. During the 2 minutes following a voice request, it polls every 0.4 seconds. If KingHost complains, increase `LENTO` in `ponte/views.py`; values above 5 delay the first response.
- Each utterance occupies a server process for up to 5.5 seconds.
- Questions and answers are deleted after 2 minutes, during the next agent query.
- The site stores only device codes and last access time.

# Shutdown

1. In the Alexa console, under **Test**, select **Off**.
2. In the `studio` folder: `docker compose -f compose.yaml -f compose.kinghost.yaml rm -sf relay`.
3. In the KingHost dashboard, remove only the application `domus`. None of the other systems are used by it.
