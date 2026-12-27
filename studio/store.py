"""settings.bin cifrado, com escrita atômica e migração do esquema 1.0."""

import hashlib
import json
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from models import SCHEMA, Config


def write(path: Path, data: bytes) -> None:
    if hasattr(path, "put"):  # gaveta do banco (drawers.py)
        return path.put(data)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    tmp.chmod(0o600)
    tmp.replace(path)


def save(path: Path, vault: Fernet, config: Config) -> None:
    write(path, vault.encrypt(config.model_dump_json().encode()))


def backup_path(path: Path) -> Path:
    return path.with_name("settings.v1.bak")


def load(path: Path, vault: Fernet) -> Config:
    if not path.exists():
        return Config()
    sealed = path.read_bytes()
    try:
        data = json.loads(vault.decrypt(sealed))
    except InvalidToken:
        raise RuntimeError(
            "STORAGE_KEY não abre settings.bin. Restaure o studio/.env original; "
            "nada foi alterado."
        ) from None
    version = data.get("version", 1)
    if version > SCHEMA:
        raise RuntimeError("settings.bin foi gravado por uma versão mais nova.")
    if version == SCHEMA:
        return Config.model_validate(data)
    # 1.0 → 1.1: valida antes de gravar; o original cifrado fica ao lado para a reversão.
    config = Config.model_validate({**data, "version": SCHEMA})
    backup = backup_path(path)
    if backup.exists():
        previous = backup.read_bytes()
        if previous != sealed:
            # Preserva também a primeira migração se a 1.0 foi usada após reverter.
            archive = backup.with_name(f"settings.v1.{hashlib.sha256(previous).hexdigest()}.bak")
            if not archive.exists():
                write(archive, previous)
    write(backup, sealed)
    save(path, vault, config)
    return config
