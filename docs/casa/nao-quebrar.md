# Não quebrar

🟢 Coberto por `studio/test_house.py`, `tests/ha/check_house.py` (Home Assistant real) ou `tests/panel/check_house.py` (Chrome).

| Invariante | Por quê | Onde · teste |
|---|---|---|
| Rotas `/ha` só no painel, com token | O acesso é de administrador do Home Assistant | `CASA` · `test_routes_are_closed_and_addresses_local` |
| O token nunca vai ao navegador nem ao modelo de linguagem | Ele controla a casa toda | `ha_token` em `private` · `check_house.py` |
| Senhas do Home Assistant e das marcas não são guardadas nem registradas | Passam direto | `house.py` · `check_house.py` |
| Em instalação existente, a senha é digitada na página do Home Assistant | O Domus não precisa conhecê-la | `/ha/login` · `check_house.py` |
| O código da entrada só vale com o pedido desta tela, uma vez e por 10 minutos | Outra página não conecta a conta dela | `logins` · `check_house.py` |
| Só entra na conversa o que a pessoa marcou; aparelho fora da lista é recusado | Consentimento | `/ha/authorize` · `check_house.py` |
| Tomada com nome de portão, bomba, aquecedor e afins vem desmarcada, com aviso | Pode mover ou aquecer algo | `CAREFUL` · `test_risky_plugs` |
| Textos das integrações são texto, nunca HTML nem instrução | Vêm de terceiros | `plain` · `test_fields_and_texts` |
| O radar só pergunta quem está na rede; não entra em nenhum aparelho e ignora VPN | Privacidade | `radar.py` · `test_radar_asks_only_the_home_network` |
| Pacote malformado da rede não derruba nada | Qualquer aparelho pode enviar | `test_radar_survives_hostile_packets` |
| O ajudante só escuta na rede interna do WSL, com chave nova a cada início, e só tem comando fixo | Ele abre programas no Windows | `ponte_wsl.py` 🟡 sem teste automático |
