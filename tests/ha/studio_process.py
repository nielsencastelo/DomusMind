"""Studio real em um soquete, com rede de saída simulada. Só para testes.

As rotas /control existem apenas aqui; não fazem parte do produto.
"""

from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
import testkit as k  # noqa: E402
import uvicorn  # noqa: E402

s, net = k.s, k.Net()
net.patch().start()
delay = {"s": 0.0}
real_camera = s.camera


def camera(c):
    time.sleep(delay["s"])
    return real_camera(c)


s.camera = camera


@s.voice.get("/control/reset")
async def reset():
    s.work.cancel_owner()
    k.reset(k.config())
    net.calls.clear()
    delay["s"] = 0.0
    return {}


@s.voice.get("/control/two-cameras")
async def two():
    t = s.cfg.terminals[0].model_copy(update={"cameras": ["esc", "coz"], "room": ""})
    s.cfg = s.cfg.model_copy(update={"terminals": [t, s.cfg.terminals[1]]})
    return {}


@s.voice.get("/control/slow/{seconds}")
async def slow(seconds: float):
    delay["s"] = seconds
    return {}


@s.voice.get("/control/off")
async def off():
    s.cfg = s.cfg.model_copy(update={"allow_voice": False})
    return {}


@s.voice.get("/control/calls")
async def calls():
    return {
        "chat": len(net.paths("/api/chat")),
        "events": list(s.events),
        "states": [j.state for j in s.work.items.values()],
    }


uvicorn.run(s.voice, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
