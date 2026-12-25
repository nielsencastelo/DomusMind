"""Gera docs/implementacao/rosto.openapi.json a partir das rotas reais. Rode no ambiente do Studio."""

import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "studio"))
from fastapi.openapi.utils import get_openapi
from testkit import s

routes = [r for r in s.app.routes if "rostos" in getattr(r, "tags", ())]
spec = get_openapi(title="DomusMind Studio · rostos", version=s.VERSION, routes=routes)
out = root / "docs/implementacao/rosto.openapi.json"
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
print(len(spec["paths"]), "caminhos")
