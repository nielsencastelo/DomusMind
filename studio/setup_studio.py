"""Cria studio/.env na primeira vez, com senhas novas e o modelo das câmeras. Nunca muda o que já está preenchido."""

import base64
import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parent
path = root / ".env"
SEEDS = """
# -- Ponto de partida, opcional ------------------------------------------------
# Preencha, tire o # da frente e ligue o Domus: ele cadastra sozinho. Vazio, o painel pede no primeiro uso.
# As senhas ficam legiveis neste arquivo: nao o envie a ninguem.
#
# Chave do Gemini, criada em https://aistudio.google.com/apikey
#GEMINI_API_KEY=''
# yes: permite enviar ao Google as fotos das cameras que voce pedir para analisar
#GEMINI_IMAGES=no
#
# Cameras, de CAMERA_1 a CAMERA_16, sempre entre aspas simples:
#   nome | comodo | marca | IP | usuario | senha
# Marcas: hikvision, yoosee, intelbras, tapo, reolink. Para outra, use "outra" e ponha no fim | /caminho-rtsp
#CAMERA_1='Entrada | Garagem | hikvision | 192.168.0.10 | admin | senha-da-camera'
#CAMERA_2='Sala | Sala | yoosee | 192.168.0.11 | admin | senha-da-conexao-NVR'
"""


def main():
    if not path.exists():
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf8", newline="\n") as f:
            f.write(
                "ADMIN_TOKEN=" + secrets.token_urlsafe(32)
                + "\nVOICE_TOKEN=" + secrets.token_hex(32)
                + "\nASSIST_TOKEN=" + secrets.token_hex(32)
                + "\nSTORAGE_KEY=" + base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
                + "\nOLLAMA_URL=http://host.docker.internal:11434\nDOMUS_URL=http://host.docker.internal:8000\nHA_URL=http://host.docker.internal:8123\n")
    if "GEMINI_API_KEY=" not in path.read_text(encoding="utf8"):  # acrescenta o modelo uma vez, sem tocar no resto
        with open(path, "a", encoding="utf8", newline="\n") as f:
            f.write(SEEDS)
    if not any(line.startswith("DB_PASSWORD=") for line in path.read_text(encoding="utf8").splitlines()):  # instalação anterior ao banco
        with open(path, "a", encoding="utf8", newline="\n") as f:
            f.write("\nDB_PASSWORD=" + secrets.token_hex(24) + "\n")
    print("Credenciais locais em", path, "— não compartilhe. Use ADMIN_TOKEN para entrar.")


if __name__ == "__main__":
    main()
