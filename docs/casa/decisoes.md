# Decisions

## 26/12/2026 · Automatic Configuration

Origin: the user opened the screen and did not know where to generate a token in Home Assistant.

| Decision | Reason |
|--------|--------|
| Use Home Assistant's own onboarding and integration routes | They are the same ones its website uses; nothing is written directly to the files |
| Home Assistant's sign-in page instead of asking for the password | Works with two-step verification |
| Long-lived access called "DomusMind" | The user can see and revoke it in their own profile |
| Home Assistant usage statistics are not turned on | No one authorized them |
| Helper on Windows | Docker and WSL do not receive the network announcements |
| When Home Assistant has no room, suggest the one that appears in the device name (`house.py:devices`) 🟡 no test of its own | Sonoff devices arrive without a room |
| Authorizing also allows turning on and off | Previously there were two screens, and the user stopped midway |

**Verified:** real Home Assistant 2026.12.3, fresh and temporary: account, access, simulated devices, integrations, and sign-in through the page. On the user's network, the radar found an Amazon device.

## Limits

- 🔴 Still to be tested with a physical device, with Sonoff, and with **Start it for me** in Docker.
- 🟡 Sonoff and Tuya rarely announce themselves: the way in is the brand's account.
- 🟡 The access has administrator privileges, required to add integrations.
- 🟡 Only lights, smart plugs, and switches. TVs, air conditioners, and curtains are left out.
- 🟡 Some integrations lack translation and appear in English.
