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
print("Credenciais locais em", path, "— não compartilhe. Use ADMIN_TOKEN para entrar.")
