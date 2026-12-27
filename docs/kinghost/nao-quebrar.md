# Invariants

Verification: `bash tests/run_wsl.sh` and `bash tests/kinghost/implantacao.sh`, in WSL. All 🟢, except as noted.

| Invariant | Reason | Where · Test |
|---------|--------|-------------|
| Only pure Python packages on the server | The systems share Apache; `cryptography` may fail there and affect the other sites | `requirements.txt` · `implantacao.sh` |
| 🟡 `domus.wsgi` and `env_domus` are dedicated; nothing in `lagoanova` or `nazaapp` | Do not take down other clients | `domus.wsgi` |
| Code compatible with Python 3.8+ | Server version unknown; the suite uses 3.9 | All |
| Every request to `/alexa/` has its Amazon signature verified before the content is read | The address is public | `assinatura.py` · `test_forged_requests`, `test_bad_chains` |
| Certificate is only fetched from `s3.amazonaws.com/echo.api/` | Prevents using the site to access other locations | `endereco` · `test_only_amazon_address` |
| Time difference of up to 150 s and skill ID checked | Prevents replays and requests from other skills | `views.py:alexa` · `test_old_or_other_skill` |
| Each question goes to the home computer only once | Prevents duplicate photos | `views.py:buscar` · `test_question_goes_once_and_returns` |
| Password in `X-Domus-Token`, not in `Authorization` | Apache often discards the second header | `views.py:_casa` · `test_home_password` |
| The final decision on camera and terminal is made by Studio | The site does not know the permissions | `test_completo.py` |
| Logs without question, answer, or device code | Privacy | `views.py`, `relay_agent.py` |
| `/alexa/` never accepts an unsigned request, not even in tests; `simular` is command line only | The address is public | `simular.py` · `test_forged_requests`, `test_simulated_question` |
| `.env` stays out of the Docker image | Do not leak passwords | `kinghost/.dockerignore` |
| The agent reports only its state to Studio (`ok`, `refused`, `offline`), using `VOICE_TOKEN` | The dashboard shows the connection without exposing the address or content | `relay_agent.py:tell`, `server.py:relay_state` · `test_relay_state_and_alexa_steps` |
| Response in less than 8 s | Alexa's timeout limit | `ESPERA` · `test_completo.py` |
