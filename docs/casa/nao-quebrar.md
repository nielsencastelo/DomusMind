# Invariants

🟢 Covered by `studio/test_house.py`, `tests/ha/check_house.py` (real Home Assistant) or `tests/panel/check_house.py` (Chrome).

| Invariant | Why | Where · Test |
|----------|-----|-------------|
| Routes `/ha` only on the dashboard, with token | The access is that of a Home Assistant administrator | `CASA` · `test_routes_are_closed_and_addresses_local` |
| The token is never sent to the browser nor to the language model | It controls the entire house | `ha_token` in `private` · `check_house.py` |
| Home Assistant and brand passwords are never stored or logged | They pass straight through | `house.py` · `check_house.py` |
| In existing installations, the password is typed on Home Assistant's own page | Domus does not need to know it | `/ha/login` · `check_house.py` |
| The sign-in code is only valid with the request from this screen, once and for 10 minutes | Another page cannot connect its own account | `logins` · `check_house.py` |
| Only what the user checked enters the conversation; devices outside the list are refused | Consent | `/ha/authorize` · `check_house.py` |
| Smart plugs named gate, pump, heater, and the like come unchecked, with a warning | They may move or heat something | `CAREFUL` · `test_risky_plugs` |
| Integration texts are plain text, never HTML or instructions | They come from third parties | `plain` · `test_fields_and_texts` |
| The radar only asks who is on the network; it does not log in to any device and ignores VPNs | Privacy | `radar.py` · `test_radar_asks_only_the_home_network` |
| Malformed network packets do not crash anything | Any device can send packets | `test_radar_survives_hostile_packets` |
| The helper only listens on the WSL internal network, with a new key on each startup, and only has fixed commands | It opens programs on Windows | `ponte_wsl.py` 🟡 no automated test |
