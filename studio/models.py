"""Configuração do Studio 1.1: campos da 1.0 mais câmeras, terminais e entidades."""

import hashlib
import ipaddress
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA = 2
PRIMARY = "principal"
ID = r"^[a-z0-9][a-z0-9_-]{0,47}$"
PATH = r"^(?:/[A-Za-z0-9/_.=?&-]{1,120})?$"
ENTITY = r"^(?:light|switch|input_boolean|binary_sensor|sensor)[.][a-z0-9_]+$"
SWITCHABLE = ("light", "switch", "input_boolean")
VIRTUAL = "input_boolean."


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=2048)


class Camera(Base):
    id: str = Field(pattern=ID)
    name: str = Field(min_length=1, max_length=60)
    room: str = Field(default="", max_length=60)
    # synthetic desenha a cena no servidor: serve para testar sem câmera e marca simulated.
    kind: Literal["rtsp", "synthetic"] = "rtsp"
    host: str = ""
    port: int = Field(default=554, ge=1, le=65535)
    channel: int = Field(default=1, ge=1, le=999)
    stream: Literal[1, 2] = 2
    path: str = Field(default="", pattern=PATH)
    username: str = ""
    password: str = ""


class Terminal(Base):
    id: str = Field(pattern=ID)
    name: str = Field(min_length=1, max_length=60)
    room: str = Field(default="", max_length=60)
    kind: Literal["alexa", "assist", "simulated"] = "assist"
    # alexa: SHA-256 do deviceId. assist: device_id do registro do Home Assistant.
    origin: str = Field(default="", pattern=r"^(?:[a-f0-9]{32}|[a-f0-9]{64})?$")
    active: bool = True
    ask: bool = True
    camera: bool = False
    cameras: list[str] = Field(default_factory=list, max_length=16)
    entities: bool = False
    actions: bool = False
    cloud: bool = False
    satellite: str = Field(default="", pattern=r"^(?:assist_satellite[.][a-z0-9_]+)?$")
    voice_tested: str = Field(default="", max_length=40)


class Entity(Base):
    entity_id: str = Field(pattern=ENTITY)
    name: str = Field(min_length=1, max_length=60)
    room: str = Field(default="", max_length=60)
    actions: bool = False


class Config(Base):
    version: int = SCHEMA
    # Campos da 1.0. host..password descrevem a câmera "principal".
    host: str = ""
    port: int = Field(default=554, ge=1, le=65535)
    channel: int = Field(default=1, ge=1, le=999)
    stream: Literal[1, 2] = 2
    username: str = ""
    password: str = ""
    gemini: str = ""
    ha_token: str = ""
    entity: str = Field(
        default="", pattern=r"^(?:(light|switch|binary_sensor|sensor)[.][a-z0-9_]+)?$"
    )
    text: Literal["ollama", "gemini"] = "ollama"
    vision: Literal["ollama", "gemini"] = "ollama"
    local: str = Field(default="gemma3:4b", pattern="^[a-zA-Z0-9_./:-]{1,100}$")
    cloud: str = Field(default="gemini-2.5-flash", pattern="^[a-zA-Z0-9_.-]{1,100}$")
    allow_cloud: bool = False
    allow_voice: bool = False
    allow_camera: bool = False
    persona: str = Field(
        default="Você é Domus, assistente residencial. Seja objetivo e cordial.",
        max_length=500,
    )
    # Campos da 1.1.
    camera_name: str = Field(default="Hikvision", min_length=1, max_length=60)
    camera_room: str = Field(default="", max_length=60)
    path: str = Field(default="", pattern=PATH)
    local_vision: str = Field(default="", pattern="^[a-zA-Z0-9_./:-]{0,100}$")
    language: Literal["pt-BR", "en-US", "es-ES"] = "pt-BR"
    # gemini: voz natural e transcrição pela API; o áudio vai ao Google. browser: recursos do navegador.
    speech: Literal["browser", "gemini"] = "browser"
    speech_model: str = Field(default="gemini-3.8-flash-lite-tts", pattern="^[a-zA-Z0-9_.-]{1,100}$")
    speech_voice: Literal["Kore", "Aoede", "Leda", "Zephyr", "Puck", "Charon", "Fenrir", "Orus"] = "Kore"
    memory_turns: int = Field(default=8, ge=0, le=10)
    frame_ttl: int = Field(default=60, ge=0, le=120)
    strict_local: bool = False
    allow_anonymous: bool = False
    allow_actions: bool = False
    alexa_registered: bool = False
    # Cadastros: só mudam pelas rotas próprias, nunca pelo POST /settings.
    cameras: list[Camera] = Field(default_factory=list, max_length=16)
    terminals: list[Terminal] = Field(default_factory=list, max_length=32)
    entities: list[Entity] = Field(default_factory=list, max_length=64)


REGISTRY = ("cameras", "terminals", "entities")


def all_cameras(c: Config) -> list[Camera]:
    found = []
    if c.host:
        found.append(
            Camera(
                id=PRIMARY,
                name=c.camera_name,
                room=c.camera_room,
                **{
                    f: getattr(c, f)
                    for f in (
                        "host",
                        "port",
                        "channel",
                        "stream",
                        "path",
                        "username",
                        "password",
                    )
                },
            )
        )
    return found + c.cameras


def private_ip(host: str) -> bool:
    try:
        addr = ipaddress.IPv4Address(host)
    except ValueError:
        return False
    return any(
        addr in ipaddress.ip_network(n)
        for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    )


def v1_id(origin: str) -> str:
    """Identificador de 64 posições usado no /voice v1 para a origem cadastrada."""
    return origin if len(origin) == 64 else hashlib.sha256(origin.encode()).hexdigest()
