# Decisions

## 26/12/2026 · Automatic Configuration

Origin: the user opened the screen and did not know where to generate a token in Home Assistant.

| Decision | Reason |
|--------|--------|
| Use Home Assistant's onboarding and integrations routes | They are identical to the website; nothing is written directly into files |
| Home Assistant login page instead of password prompt | Works with two-factor verification |
| Long-term access called "DomusMind" | The user sees and revokes it in her profile |
| Home Assistant usage statistics are not linked | No one authorized them |
| Assistant on Windows | Docker and WSL do not receive network ads |
| No room in Home Assistant, suggests what appears in the device name (`house.py:devices`) 🟡 no native test | The Sonoff device arrives without a room |
| Authorizing also grants the ability to turn on and off | Previously, two screens were required, and the user stopped midway |

**Verified:** Home Assistant 2026.12.3 real, new and temporary: account, access, simulated devices, integrations, and login via the web page. On the user's network, the radar detected an Amazon device.

## Limits

- 🔴 Missing testing with physical devices, with Sonoff, and with **"Turn On for Me"** in Docker.
- 🟡 Sonoff and Tuya rarely announce themselves: the path is through the brand's account.
- 🟡 Access has administrative privileges, required to add integrations.
- 🟡 Only lights, smart plugs, and switches are supported. TVs, air conditioners, and blinds are excluded.
- 🟡 Some integrations lack translation and appear in English.
