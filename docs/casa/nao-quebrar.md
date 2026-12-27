# Never Break

🟢 Covered by `studio/test_house.py`, `tests/ha/check_house.py` (Home Assistant real) or `tests/panel/check_house.py` (Chrome).

| Invariant | Why | Where · Test |
|----------|-----|-------------|
| Routes `/ha` only on the panel, with token | Access is restricted to Home Assistant admin | `CASA` · `test_routes_are_closed_and_addresses_local` |
| The token is never sent to the browser nor to the language model | It controls the entire house | `ha_token` in `private` · `check_house.py` |
| Home Assistant and brand passwords are never stored or recorded | They pass directly | `house.py` · `check_house.py` |
| In existing installations, the password is entered on the Home Assistant login page | Domus does not need to know it | `/ha/login` · `check_house.py` |
| The entry code is valid only once, via this screen, for 10 minutes | No other page connects to its account | `logins` · `check_house.py` |
| Only what the user marks enters the conversation; devices outside the list are rejected | User consent | `/ha/authorize` · `check_house.py` |
| Smart plugs named "gate", "pump", "heater", and similar are unchecked, with a warning | They can be moved or heated | `CAREFUL` · `test_risky_plugs` |
| Integration texts are plain text, never HTML or instructions | They come from third parties | `plain` · `test_fields_and_texts` |
| The radar only asks who is on the network; it does not enter any device and ignores VPN | Privacy | `radar.py` · `test_radar_asks_only_the_home_network` |
| Malformed network packets do not crash anything | Any device can send packets | `test_radar_survives_hostile_packets` |
| The assistant only listens on the WSL internal network, with a new key on each startup, and only has a fixed command | It opens programs on Windows | `ponte_wsl.py` 🟡 no automated test |
