"""Ponto de partida no .env: câmeras e chave do Gemini cadastradas ao ligar. Sem elas, o painel pede o cadastro no primeiro uso.

Cada linha entra uma vez. Mudar a linha atualiza a câmera; apagar a câmera no painel não a traz de volta."""

import hashlib
import json
import re
import unicodedata

from cryptography.fernet import InvalidToken

import store
from models import PRIMARY, Camera, all_cameras, private_ip

# O que muda de uma marca para outra. path vazio usa o canal da Hikvision. O segundo fluxo é menor e basta para analisar.
BRANDS = {
    "hikvision": dict(name="Hikvision", path="", user="admin", help="Use o usuário e a senha da própria câmera, os mesmos da página dela no navegador."),
    "yoosee": dict(name="Yoosee", path="/onvif2", user="admin", help="No aplicativo Yoosee, abra as configurações da câmera, ative RTSP ou “conexão NVR” e crie uma senha. O usuário costuma ser admin. O IP aparece nas informações do aparelho ou no roteador. Nem todo modelo tem essa opção."),
    "intelbras": dict(name="Intelbras ou Dahua", path="/cam/realmonitor?channel=1&subtype=1", user="admin", help="Use o usuário e a senha da própria câmera. Em alguns modelos Mibo, a senha é a chave de acesso da etiqueta."),
    "tapo": dict(name="TP-Link Tapo", path="/stream2", user="", help="No aplicativo Tapo, em configurações avançadas, crie a “conta da câmera”. É esse usuário e essa senha que valem aqui."),
    "reolink": dict(name="Reolink", path="/h264Preview_01_sub", user="admin", help="No aplicativo Reolink, em configurações de rede avançadas, ligue a porta RTSP."),
    "outra": dict(name="Outra marca", path="", user="admin", help="Procure no manual o caminho RTSP, a parte do endereço que vem depois do IP."),
}


def plain(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in text if not unicodedata.combining(c))).strip("-")


def camera(line):
    """nome | cômodo | marca | IP | usuário | senha | caminho (opcional). ValueError diz o que falta, sem repetir a linha."""
    parts = [p.strip() for p in line.split("|")]
    if len(parts) not in (6, 7):
        raise ValueError("use nome | cômodo | marca | IP | usuário | senha")
    name, room, brand, host, user, password = parts[:6]
    if plain(brand) not in BRANDS:
        raise ValueError("marca desconhecida; use " + ", ".join(BRANDS))
    if not private_ip(host):
        raise ValueError("o IP precisa ser o da rede de casa, como 192.168.0.10")
    if not plain(name) or not password:
        raise ValueError("faltou o nome ou a senha")
    known = BRANDS[plain(brand)]
    return Camera(id=(plain(name)[:46] + ("-1" if plain(name) == PRIMARY else "")).strip("-"), name=name, room=room, host=host, username=user or known["user"], password=password, path=parts[6] if len(parts) == 7 else known["path"])


def apply(cfg, env, place, vault, model):
    """Devolve (configuração, avisos, guardar). Só altera o que é novo no .env desde a última vez; `guardar` anota isso, depois de salvar."""
    try:
        done = json.loads(vault.decrypt(place.read_bytes()))
    except (OSError, InvalidToken, ValueError):
        done = {}
    lines = {k: v.strip() for k, v in env.items() if re.fullmatch(r"CAMERA_\d{1,2}|GEMINI_API_KEY", k) and v.strip()}
    marks = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in lines.items()}
    new, warned = cfg, []
    for key in sorted((k for k in lines if marks[k] != done.get(k)), key=lambda k: (k[0], len(k), k)):
        if key == "GEMINI_API_KEY":
            if not cfg.gemini or key in done:
                photos = env.get("GEMINI_IMAGES", "").strip().lower() in ("1", "sim", "yes", "si", "sí", "true")
                new = new.model_copy(update=dict(gemini=lines[key], **({} if cfg.gemini else dict(
                    text="gemini", speech="gemini", cloud=model, allow_cloud=photos, vision="gemini" if photos else new.vision))))
            continue
        try:
            cam = camera(lines[key])
        except ValueError as exc:
            warned.append(f"{key}: {'campo inválido' if hasattr(exc, 'errors') else exc}.")
            marks.pop(key)
            continue
        same = next((c for c in all_cameras(new) if c.id == cam.id or (c.host, c.path) == (cam.host, cam.path)), None)
        if same and not any(c.id == same.id for c in new.cameras):
            continue  # é a câmera principal, editada no painel
        cam = cam.model_copy(update=dict(id=same.id)) if same else cam
        kept = [cam if c.id == cam.id else c for c in new.cameras] if same else [*new.cameras, cam]
        if len(kept) > 16:
            warned.append(f"{key}: limite de 16 câmeras.")
            break
        new = new.model_copy(update=dict(cameras=kept))
    now = {**done, **marks}
    return new, warned, lambda: now != done and store.write(place, vault.encrypt(json.dumps(now).encode()))
