# Home: Lights and smart plugs without opening Home Assistant

The **Automation** screen in Studio starts, connects, and configures Home Assistant on behalf of the user.

Authority: tests > code > documentation.

| Document | Purpose |
|--------|--------|
| [nao-quebrar.md](nao-quebrar.md) | **Read before making changes** |
| [decisoes.md](decisoes.md) | Design rationale, limits, and open issues |
| [../studio/aparelhos.md](../studio/aparelhos.md) | Usage, phrases, and common problems |

| Code | Role |
|-----|------|
| `studio/house.py` | Talks to Home Assistant: account, access, devices, and integrations |
| `studio/radar.py` | Devices that announce themselves on the network |
| `studio/server.py` | Routes under `/ha` |
| `studio/web/house.js`, `ha-return.*` | Screen and return from the sign-in |
| `scripts/ponte_wsl.py` | Windows helper: network, Ollama, and Docker |

## The three steps

| Step | What the user does | What Domus does |
|-----|-------------------|----------------|
| 1. Turn on | Clicks **Start it for me** | Opens Docker Desktop and starts only Home Assistant |
| 1. Connect, new installation | Chooses name, username, and password | Creates the owner account, completes the initial setup, and generates access |
| 1. Connect, existing installation | Signs in on Home Assistant's own page | Generates access. Nobody copies a token |
| 2. Devices | Reviews and clicks **Authorize selected** | Brings in the name and room, and enables turning on and off |
| 3. Add | Chooses a discovered device or the brand, and answers the questions | Shows the integration's steps right here, in the dashboard's language |

Brands that require signing in on their own website, or screens the dashboard cannot draw, open the Home Assistant page at that point.

## Where each part works

| How it runs | Start it for me | Search the network |
|---------|----------------|------------------|
| `RODAR-WSL.ps1` | yes | yes |
| Docker on Windows | shows the command | no: Docker does not see the home network |
| Studio directly on Linux | shows the command | yes |

## Routes

All on the dashboard, using the `ADMIN_TOKEN`, except `GET /ha/return`, which is just a page. Errors include `detail` and `code`.

`GET /ha/status` (`off`, `new`, `login`, `ready`) · `POST /ha/start`, `/ha/address`, `/ha/setup`, `/ha/login`, `/ha/connect` · `GET /ha/devices`, `/ha/radar` · `POST /ha/authorize` · `/ha/flows` and `/ha/flows/{id}`.

## Testing

```bash
E=~/dm11/casa; ~/dm11/uv venv -p 3.14 $E && ~/dm11/uv pip install -p $E/bin/python homeassistant==2026.12.3 home-assistant-frontend==20261125.7
~/dm11/studio/bin/python tests/ha/check_house.py      # WSL: real Home Assistant, fresh and temporary
```

On Windows: `python -B tests/panel/check_house.py PASTA`. On first run, Home Assistant may download additional dependencies.
