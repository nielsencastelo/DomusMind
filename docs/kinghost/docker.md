# Docker Bridge: on this computer or on a VPS

The bridge is the site that receives Alexa and holds the query until the home computer retrieves it. The same code is used in all three locations:

| Location | Purpose | Does real Alexa reach it? |
|--------|--------|---------------------------|
| On this computer | Test without publishing | No: Amazon requires a public address with HTTPS |
| On a VPS | Real usage, in container | Yes |
| KingHost | Real usage, without container | Yes; follow [README.md](README.md) |

Use only one at a time: the Studio communicates with the address stored in `RELAY_URL`.

## On This Computer

In the `kinghost` folder:

```powershell
py -3 domus/criar_env.py amzn1.ask.skill.pendente localhost,host.docker.internal
docker compose up -d --build
```

Open <http://localhost:8090>: you should see "Domus online." In `studio/.env`, add the line showing `RELAY_TOKEN` and:

```env
RELAY_URL=http://host.docker.internal:8090
```

Run `./INICIAR.ps1` in the root directory. In the dashboard, enable the voice bridge under **Assistant**. Then, instead of using Alexa:

```powershell
docker compose exec ponte python manage.py simular "quanto é sete vezes oito"
```

If it responds with "not authorized" or "failed to complete," register in **Terminals** the code that appears as pending, with the type **Echo original**. If the AI is Gemini, also check **Allow this terminal to use Gemini**.

## On a VPS

Requires Ubuntu or Debian with ports 80 and 443 free.

1. **Domain Address.** Create an A record in your domain's DNS for `domus` pointing to the VPS IP. Example: `domus.nazaap.com`. The current site on KingHost remains unchanged. For testing only, skip DNS and use `1-2-3-4.sslip.io`, replacing the numbers with your actual IP.
2. **Transfer.** In the project root, on a clean clone or without the `kinghost/domus/.env` test file:

   ```powershell
   scp -r kinghost root@IP_DA_VPS:/opt/domus
   ```

3. **Installation.** On the VPS:

   ```bash
   cd /opt/domus
   bash vps.sh domus.nazaap.com amzn1.ask.skill.SEU_ID
   ```

   The script installs Docker if missing, creates passwords, starts the bridge, and obtains the HTTPS certificate. Still no skill? Omit the ID and repeat the command with it later; passwords remain unchanged.
4. **At Home.** In `studio/.env`, set `RELAY_URL=https://domus.nazaap.com` and the `RELAY_TOKEN` shown. Run `./INICIAR.ps1`.
5. **Skill.** In **Endpoint**, use `https://domus.nazaap.com/alexa/`, with the trailing slash. The rest is in the [Alexa guide](../alexa/README.md).

Authorize an Echo on the VPS:

```bash
cd /opt/domus
docker compose exec ponte python manage.py aparelhos
docker compose exec ponte python manage.py aparelhos --autorizar CODIGO
```

## Precautions

- `domus/.env` and `.env` files remain outside Git, the image, and the ZIP. Do not send them via chat.
- Only HTTPS is publicly accessible. Port 8090 serves only the local machine.
- `docker compose down` shuts down the service and retains authorized devices. With `-v`, devices are deleted.
- Prefer SSH key authentication when accessing the VPS rather than using root password.
