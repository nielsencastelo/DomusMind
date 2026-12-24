"""Terminal simulado que segue as regras de continuação e de espera do hassmic.

Adaptado de tests/fake_ha_remote_followup.py e tests/fake_ha_remote_retry.py de
https://github.com/Gamer92000/echo-dot-assist, revisão
b4016c4371298fbbaeee1867ddc8322161757c41.
Copyright (c) 2026 Julian Imhof. Licença MIT; texto em LICENSE.echo-dot-assist.

Mudanças: no original, o teste faz o papel do Home Assistant contra o programa em C. Aqui o
Home Assistant é real e este objeto faz o papel do terminal, com as regras que aqueles testes
verificam. Não há áudio, protocolo ESPHome nem Echo físico.
"""

USE_VAD, USE_WAKE_WORD = 1, 2
FIRST, MAX = 1.0, 4.0  # espera após falha antes da palavra de ativação, como no original


class Terminal:
    """Guarda as flags de cada pedido, como a lista `flags` do teste original."""

    def __init__(self):
        self.flags = [USE_VAD | USE_WAKE_WORD]
        self.waits = []
        self.last_heard = self.last_reply = ""
        self._continue = self._woke = self._failed = False
        self._wait = FIRST

    def on_event(self, event, data=None):
        """Recebe os eventos que o Home Assistant manda ao satélite ESPHome."""
        data = data or {}
        if event == "RUN_START":
            self.last_heard = self.last_reply = ""
            self._continue = self._failed = False
            self._woke = not self.flags[-1] & USE_WAKE_WORD
        elif event == "WAKE_WORD_END":
            self._woke = True
        elif event == "STT_END":
            self.last_heard = data["text"]
        elif event == "INTENT_END":
            self._continue = data["continue_conversation"] == "1"
        elif event == "TTS_START":
            self.last_reply = data["text"]
        elif event == "ERROR":
            self._failed = True
        elif event == "RUN_END":
            if self._failed and not self._woke:
                self.waits.append(self._wait)
                self._wait = min(self._wait * 2, MAX)
            else:
                self._wait = FIRST
            wake = 0 if self._continue else USE_WAKE_WORD
            self.flags.append(USE_VAD | wake)
