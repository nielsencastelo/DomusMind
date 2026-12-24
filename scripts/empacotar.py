"""Gera DomusMind_1.1.zip fora da árvore. Uso: python scripts/empacotar.py [destino.zip]

Leva o que o Git conhece mais os arquivos novos não ignorados. Notebooks vão sem saídas nem anexos.
Para se encontrar segredo, banco ou arquivo de ambiente.
"""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "DomusMind_1.1.zip"
BANNED = re.compile(r"(^|/)(\.env(\..+)?|settings\.(bin|v\d.*)|node_modules|__pycache__|\.next|\.state|\.git)(/|$)"
                    r"|\.(sqlite3|db|pt|wav|mp3|pyc|zip|key)$")
SECRET = re.compile(rb"AIza[\w-]{30,}|sk-[A-Za-z0-9]{20,}|gh[ps]_\w{30,}|AKIA[A-Z0-9]{16}|eyJhbGci[\w-]{20,}\.[\w-]{20,}"
                    rb"|-----BEGIN (?:RSA |EC )?PRIVATE KEY|(?:TOKEN|PASSWORD|SECRET_KEY|STORAGE_KEY)=[\w+/=-]{30,}"
                    rb"|rtsp://[^\s:/\"'{}<$]+:[^\s@\"'{}<$]+@\d")
EXAMPLES = {".env.example"}


def notebook(raw):
    nb = json.loads(raw)
    for cell in nb["cells"]:
        cell["metadata"] = {}
        cell.pop("attachments", None)
        if cell["cell_type"] == "code":
            cell["outputs"], cell["execution_count"] = [], None
    nb["metadata"] = {}
    return json.dumps(nb, ensure_ascii=False, indent=1).encode()


def main():
    if ROOT in OUT.resolve().parents:
        raise SystemExit("O ZIP precisa ficar fora do projeto.")
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, check=True,
                           capture_output=True).stdout.decode().split("\0")
    files, bad = {}, []
    for name in sorted({n for n in names if n and (ROOT / n).is_file()}):
        if name not in EXAMPLES and BANNED.search(name):
            bad.append(name)
            continue
        raw = (ROOT / name).read_bytes()
        if name.endswith(".ipynb"):
            raw = notebook(raw)
        if SECRET.search(raw):
            bad.append(name + " (parece conter segredo)")
        if name.endswith((".sh", ".wsgi")):
            raw = raw.replace(b"\r\n", b"\n")
        files[name] = raw
    if bad:
        raise SystemExit("Não gerado. Revise:\n" + "\n".join(bad))
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for name, raw in files.items():
            info = zipfile.ZipInfo("DomusMind/" + name, (2026, 12, 24, 12, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if name.endswith(".sh") else 0o644) << 16
            z.writestr(info, raw)
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None and {n.split("/")[0] for n in z.namelist()} == {"DomusMind"}
    print(f"{OUT}\n{len(files)} arquivos, {OUT.stat().st_size} bytes\nSHA-256 {hashlib.sha256(OUT.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
