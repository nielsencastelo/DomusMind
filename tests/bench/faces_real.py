"""Fluxo completo pelo HTTP do painel com os modelos reais e a base LFW. Uso: faces_real.py <pasta lfw_funneled>

Cadastra 10 pessoas com 3 fotos cada e identifica outras fotos delas e de 200 desconhecidos.
"""

import base64
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
from fastapi.testclient import TestClient
from testkit import Net, config, reset, s

root = Path(sys.argv[1])
b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
reset(config())
net = Net()
net.patch().start()
ui = TestClient(s.app, headers={"Authorization": "Bearer " + s.ADMIN})
assert ui.post("/faces/settings", json=dict(enabled=True)).json()["enabled"]
people = sorted((d for d in root.iterdir() if d.is_dir() and len(list(d.iterdir())) >= 12), key=lambda d: d.name)
known, reasons = {}, {}
for d in people:
    if len(known) == 10:
        break
    photos, good = sorted(d.iterdir()), []
    for p in photos:
        r = ui.post("/faces/check", json=dict(image=b64(p))).json()
        reasons[r["code"]] = reasons.get(r["code"], 0) + 1
        if r["ok"]:
            good.append(p)
        if len(good) == 3:
            break
    name = "Pessoa " + "ABCDEFGHIJ"[len(known)]
    r = ui.post("/faces/people", json=dict(name=name, consent=True, images=[b64(p) for p in good])) if len(good) == 3 else None
    if r is not None and r.status_code == 200:
        known[name] = [p for p in photos if p not in good][:9]
    else:
        reasons["cadastro recusado"] = reasons.get("cadastro recusado", 0) + 1
print("conferência das fotos:", reasons, "| cadastradas:", len(known))
hit = miss = swap = 0
times = []
for name, photos in known.items():
    for p in photos:
        start = time.perf_counter()
        found = ui.post("/faces/identify", json=dict(image=b64(p))).json()["faces"]
        times.append((time.perf_counter() - start) * 1000)
        said = found[0]["person"] and found[0]["person"]["name"] if found else None
        hit, miss, swap = hit + (said == name), miss + (said is None), swap + (said not in (None, name))
strangers = [next(d.iterdir()) for d in sorted(root.iterdir()) if d.is_dir() and len(list(d.iterdir())) == 1][:200]
wrong = sum(any(f["person"] for f in ui.post("/faces/identify", json=dict(image=b64(p))).json()["faces"]) for p in strangers)
print(f"conhecidos: {hit} certos, {miss} não reconhecidos, {swap} trocados | {len(strangers)} desconhecidos: {wrong} confundidos")
print(f"tempo por identificação: mediana {sorted(times)[len(times) // 2]:.0f} ms, máximo {max(times):.0f} ms")
name, photos = next(iter(known.items()))
print("Quem sou eu? →", ui.post("/ask", json=dict(question="Quem sou eu?", image=b64(photos[0]))).json())
print("saídas de rede:", len(net.calls))
