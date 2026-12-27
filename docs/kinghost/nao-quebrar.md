# Never Break

Verification: `bash tests/run_wsl.sh` and `bash tests/kinghost/implantacao.sh`, in WSL. All 🟢, except as noted.

| Invariant | Reason | Where · Test |
|---------|--------|-------------|
| Only pure Python packages on the server | The system shares Apache; `cryptography` may fail there and affect other sites | `requirements.txt` · `implantacao.sh` |
| 🟡 `domus.wsgi` and `env_domus` own; nothing in `lagoanova` or `nazaapp` | Prevents crashing other customers | `domus.wsgi` |
| Code compatible with Python 3.8+ | Server version unknown; the suite uses 3.9 | All |
| Every request to `/alexa/` has Amazon signature verified before content is read | The endpoint is public | `assinatura.py` · `test_forged_requests`, `test_bad_chains` |
| Certificate is only fetched from `s3.amazonaws.com/echo.api/` | Prevents using the site to access other locations | `endereco` · `test_only_amazon_address` |
| Time difference of up to 150 s and skill ID confirmed | Prevents replays and requests from other skills | `views.py:alexa` · `test_old_or_other_skill` |
| Each question goes to the home once only | Prevents duplicate photos | `views.py:buscar` · `test_question_goes_once_and_returns` |
| Password in `X-Domus-Token`, not in `Authorization` | Apache often discards the second header | `views.py:_casa` · `test_home_password` |
| Final decision on camera and terminal is made by Studio | The site does not know permissions | `test_completo.py` |
| Logs without question, answer, or device code | Privacy | `views.py`, `relay_agent.py` |
| `/alexa/` never accepts requests without signature, neither in test; `simular` is only a command-line tool | The endpoint is public | `simular.py` · `test_forged_requests`, `test_simulated_question` |
| `.env` outside Docker image | Prevents password leaks | `kinghost/.dockerignore` |
| Agent informs Studio only with state (`ok`, `refused`, `offline`) and `VOICE_TOKEN` | Dashboard shows connection without exposing endpoint or content | `relay_agent.py:tell`, `server.py:relay_state` · `test_relay_state_and_alexa_steps` |
| Response in less than 8 s | Alexa's timeout limit | `ESPERA` · `test_completo.py` |
