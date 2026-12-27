# Turn lights and smart plugs on through Domus, including Sonoff

Domus talks to Home Assistant, and Home Assistant talks to Sonoff. Alexa and the eWeLink app keep working.

**Normal path:** open **Automation** in the dashboard and follow the three steps. Domus starts, connects, and configures Home Assistant: [how it works](../casa/README.md).

Sonoff: in **3. Add devices**, choose **Sonoff (eWeLink)** and sign in with the app's username and password. If the phone app asks you to log in again,
share the devices, in eWeLink, with a second account and use that account here.

<details>
<summary>Do it by hand</summary>

## 1. Start Home Assistant

In the project folder:

```powershell
.\INICIAR.bat -Casa
```

Open <http://localhost:8123> and wait about a minute the first time. Create your account: it stays only on this computer.
Already have a Home Assistant? Skip this step and set `HA_URL` in `studio/.env`.

## 2. Connect Sonoff

1. In Home Assistant: **Settings → Devices & services → Add integration → Sonoff**.
2. Sign in with the username and password of the **eWeLink** app. Phone number or email, the same as in the app; check the country.
3. Find the light in **Devices** and test the button there. If it does not turn on through Home Assistant, it will not turn on through Domus either.

The phone app may ask you to log in again. In that case, share the devices, in eWeLink, with a second account and use that
account in Home Assistant.

## 3. Give Domus access

1. In Home Assistant, click your name → **Security → Long-lived access tokens → Create token**. Copy it. It is a password.
2. In the Domus dashboard, under **Automation**, paste it into **Home Assistant token** and save.
3. Click **Find in Home Assistant**, choose the light, and give it a short name, such as `Light`, and the room, such as `Office`. Confirm with
   **Authorise**.
4. In **Assistant**, check **Allow turning authorised devices on and off** and save.

</details>

## 4. Speak

| Say or type in Home | Result |
|---|---|
| "Turn on the office light" or "I want to turn on the office light" | turns it on and confirms the state |
| "Turn off the light" | turns it off |
| "Now turn it off", "turn it on again", "is it on?" | continues with the last device mentioned, for a few minutes |
| "Is the light on?" | checks the state |

You don't need to say the full name: "office light" matches "Office switch Light". If there is more than one possible match, it asks which one.

One device per request. Doors, gates, locks, and alarms are refused. Do not use it with a heater, pump, or equipment that
must not be turned off.

## Forgot the Home Assistant password

In the project folder: `powershell -ExecutionPolicy Bypass -File .\NOVA-SENHA-CASA.ps1`. It changes only the password and restarts Home Assistant; accounts, brands, and devices stay.
**Do not** use `docker compose down -v`: it erases everything. This only applies to the Home Assistant in Docker on this computer.

## Problems

| Domus answers | What to do |
|---|---|
| "I am not connected to any device yet" | step 3, item 3, with **Allow turning on and off by voice** checked |
| "Turning devices on and off is disabled" | step 3, item 4 |
| "I could not find that device" | use one of the names it mentioned |
| "unavailable" | Sonoff without Wi-Fi or outside eWeLink |
| "Home Assistant no longer accepts this access" | in **Automation**, click **Sign in to Home Assistant** |
| "Network failure" | Home Assistant is off: repeat step 1 |
