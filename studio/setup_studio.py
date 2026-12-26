from pathlib import Path
import base64, os, secrets

root = Path(__file__).resolve().parent
path = root / ".env"
if not path.exists():
    with os.fdopen(
        os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as f:
        print("ADMIN_TOKEN=" + secrets.token_urlsafe(32), file=f)
        print("VOICE_TOKEN=" + secrets.token_hex(32), file=f)
        print("ASSIST_TOKEN=" + secrets.token_hex(32), file=f)
        print(
            "STORAGE_KEY=" + base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
            file=f,
        )
        print(
            "OLLAMA_URL=http://host.docker.internal:11434\nDOMUS_URL=http://host.docker.internal:8000\nHA_URL=http://host.docker.internal:8123",
            file=f,
        )
if not any(line.startswith("DB_PASSWORD=") for line in path.read_text(encoding="utf8").splitlines()):  # instalação anterior ao banco
    with open(path, "a", encoding="utf8", newline="\n") as f:
        print("\nDB_PASSWORD=" + secrets.token_hex(24), file=f)
print("Credenciais locais em", path, "— não compartilhe. Use ADMIN_TOKEN para entrar.")
