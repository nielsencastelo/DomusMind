"""A rotina de “ver algo” julga certo? Pessoas com e sem óculos, em fotos públicas reduzidas ao tamanho de uma webcam.

Uso: GEMINI_API_KEY=... python tests/bench/scene_real.py    (ambiente do Studio; baixa as fotos da Wikimedia e usa a cota da chave)
"""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
WITH = ["Steve Jobs Headshot 2010-CROP.jpg", "Stephen Hawking.StarChild.jpg", "Mahatma-Gandhi, studio, 1931.jpg", "Theodore Roosevelt by the Pach Bros.jpg", "Harry S. Truman.jpg", "Bill Gates 2018.jpg", "Portrait Gandhi.jpg"]
WITHOUT = ["President Barack Obama.jpg", "Albert Einstein Head.jpg", "Marie Curie c1920.jpg", "Abraham Lincoln head on shoulders photo portrait.jpg", "Nikola Tesla.jpg"]


async def main():
    import cv2
    import httpx
    import numpy as np
    from testkit import config, reset, s

    reset(config(text="gemini", vision="gemini", gemini=os.environ["GEMINI_API_KEY"], allow_cloud=True))
    right = total = 0
    async with httpx.AsyncClient(follow_redirects=True, timeout=30, headers={"User-Agent": "scene-bench/1.0"}) as web:
        for bare, names in ((False, WITH), (True, WITHOUT)):
            for name in names:
                r = await web.get("https://commons.wikimedia.org/wiki/Special:FilePath/" + name, params={"width": 400})
                photo = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR) if r.status_code == 200 else None
                if photo is None:
                    print("sem foto ", r.status_code, name)
                    continue
                scale, frame = 330 / photo.shape[0], np.full((480, 640, 3), 110, np.uint8)
                small = cv2.resize(photo, (min(600, round(photo.shape[1] * scale)), 330), interpolation=cv2.INTER_AREA)
                frame[150:, 40 : 40 + small.shape[1]] = small
                said = await s.check_scene("a pessoa está sem óculos", frame)
                total, right = total + 1, right + (said is bare)
                print("ok " if said is bare else "ERR", "sem óculos" if bare else "com óculos", "->", said, name)
                await asyncio.sleep(.5)
    print(f"cena: {right} de {total}")


if __name__ == "__main__":
    asyncio.run(main())
