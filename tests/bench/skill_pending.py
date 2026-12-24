"""T12. Três lotes de dez terminais locais, sem Alexa, microfone ou IA."""

import asyncio
import statistics
import sys
import time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
import testkit as k
import httpx


async def measure():
    s = k.s
    devices = [f"{i:064x}" for i in range(10)]
    k.reset(k.config(terminals=[
        dict(id=f"echo{i}", name="Teste", kind="alexa", origin=device,
             camera=True, cameras=["esc"]) for i, device in enumerate(devices)
    ]))
    capture = s.capture

    async def slow(cam):
        await asyncio.sleep(3.6)
        return await capture(cam)

    async with k.REAL_CLIENT(
        transport=httpx.ASGITransport(app=s.voice), base_url="http://test",
        headers={"Authorization": "Bearer " + s.VOICE},
    ) as client:
        async def turn(device, n):
            body = dict(device=device, action="camera", request_id=f"{n:064x}")
            start = time.monotonic()
            result = await client.post("/voice", json=body)
            ms = (time.monotonic() - start) * 1000
            assert result.json()["speech"] == s.pending
            await asyncio.wait_for(s.jobs[device][1], 5)
            response = await client.post("/voice", json=dict(device=device, action="result"))
            assert "Vejo uma caixa." in response.json()["speech"]
            return ms

        net = k.Net()
        times = []
        with net.patch(), patch.object(s, "capture", slow):
            for n in range(3):
                times.extend(await asyncio.gather(*(turn(device, n) for device in devices)))
        assert len(net.paths("/api/chat")) == 30
        p95 = sorted(times)[28]
        print(f"30/30 p50={statistics.median(times):.0f} ms p95={p95:.0f} ms")
        assert p95 <= 4000


if __name__ == "__main__":
    asyncio.run(measure())
