"""Gera os contratos legíveis por máquina a partir das rotas reais, em docs/implementacao/.

Uso: python scripts/contratos.py rosto     (ambiente do Studio)
     python scripts/contratos.py eventos   (ambiente do backend)
"""

import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
name = sys.argv[1]
if name == "rosto":
    sys.path.insert(0, str(root / "studio"))
    from fastapi.openapi.utils import get_openapi
    from testkit import s

    routes = [r for r in s.app.routes if "rostos" in getattr(r, "tags", ())]
    spec = get_openapi(title="DomusMind Studio · rostos", version=s.VERSION, routes=routes)
else:
    sys.path.insert(0, str(root / "backend"))
    from app.main import app

    spec = app.openapi()
    spec["info"]["title"] = "DomusMind Platform · acesso, eventos, memória, sugestões e avisos"
    keep = ("/api/v1/auth", "/api/v1/events", "/api/v1/integrations", "/api/v1/facts", "/api/v1/proposals", "/api/v1/alerts")
    spec["paths"] = {p: v for p, v in spec["paths"].items() if p.startswith(keep)}
    used, todo = set(), [json.dumps(spec["paths"])]
    schemas = spec["components"]["schemas"]
    while todo:
        text = todo.pop()
        for key in schemas:
            if key not in used and f'"#/components/schemas/{key}"' in text:
                used.add(key)
                todo.append(json.dumps(schemas[key]))
    spec["components"] = {"schemas": {k: schemas[k] for k in sorted(used)}}
out = root / f"docs/implementacao/{name}.openapi.json"
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
print(out.name, len(spec["paths"]), "caminhos")
