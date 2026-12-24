import base64
import os
import time
from collections import defaultdict
from pathlib import Path
from typing import TYPE_CHECKING

import cv2
import numpy as np

if TYPE_CHECKING:
    from ultralytics import YOLO

from app.core.compute import torch_device
from app.core.settings import settings


async def _get_vision_config(session_factory=None) -> dict:
    """Read vision.* keys from system_config, fall back to settings."""
    try:
        if session_factory is None:
            from app.core.database import AsyncSessionLocal

            session_factory = AsyncSessionLocal
        from app.repositories.config_repo import ConfigRepository

        async with session_factory() as db:
            repo = ConfigRepository(db)
            provider = await repo.get("vision.provider")
            api_key = await repo.get("vision.gemini_api_key")
            weights = await repo.get("vision.yolo_weights")
            confidence = await repo.get("vision.yolo_confidence")
            frames = await repo.get("vision.yolo_frames")
            gemini_model = await repo.get("vision.gemini_model")
            ollama_base_url = await repo.get("vision.ollama_base_url")
            ollama_model = await repo.get("vision.ollama_model")
            provider_config = await repo.get("llm.providers")
            agent_config = await repo.get("llm.agents")

        local_config = provider_config.get("local", {}) if isinstance(provider_config, dict) else {}
        vision_agent = agent_config.get("visao", {}) if isinstance(agent_config, dict) else {}
        agent_provider = str(vision_agent.get("provider") or "").lower() if isinstance(vision_agent, dict) else ""
        agent_model = str(vision_agent.get("model") or "") if isinstance(vision_agent, dict) else ""
        if not gemini_model and agent_provider == "gemini":
            gemini_model = vision_agent.get("model")
        if not ollama_model and agent_provider == "local":
            ollama_model = agent_model
        provider_value = str(provider or "").lower()
        if provider_value == "yolo" and agent_provider == "local" and _looks_like_vision_model(agent_model):
            provider_value = "ollama"

        return {
            "provider": provider_value or ("gemini" if settings.gemini_api_key else "yolo"),
            "gemini_api_key": api_key or settings.gemini_api_key or "",
            "gemini_model": gemini_model or settings.gemini_model,
            "ollama_base_url": ollama_base_url or local_config.get("base_url") or settings.ollama_base_url,
            "ollama_model": ollama_model or local_config.get("default_model") or settings.local_model,
            "yolo_weights": weights or settings.yolo_weights,
            "yolo_confidence": float(confidence) if confidence is not None else 0.6,
            "yolo_frames": int(frames) if frames is not None else 10,
        }
    except Exception:
        return {
            "provider": "gemini" if settings.gemini_api_key else "yolo",
            "gemini_api_key": settings.gemini_api_key or "",
            "gemini_model": settings.gemini_model,
            "ollama_base_url": settings.ollama_base_url,
            "ollama_model": settings.local_model,
            "yolo_weights": settings.yolo_weights,
            "yolo_confidence": 0.6,
            "yolo_frames": 10,
        }


def _looks_like_vision_model(model_name: str) -> bool:
    value = model_name.lower()
    return any(token in value for token in ("vision", "llava", "moondream", "bakllava", "minicpm-v"))


class VisionService:
    def __init__(self):
        self.device = torch_device()
        self._model: YOLO | None = None
        self._model_path: str | None = None

    def _get_model(self, weights_path: str) -> "YOLO":
        path = Path(weights_path)
        if not path.exists():
            raise FileNotFoundError(f"Peso YOLO não encontrado: {path}")
        resolved_path = str(path.resolve())
        if self._model is None or self._model_path != resolved_path:
            from ultralytics import YOLO

            self._model = YOLO(str(path))
            self._model_path = resolved_path
        return self._model

    @staticmethod
    def _open_cap(source: str | int) -> cv2.VideoCapture:
        if isinstance(source, str) and source.isdigit():
            source = int(source)
        elif isinstance(source, str) and source.lower().startswith("rtsp://"):
            os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")
        return cv2.VideoCapture(source)

    def capture_frame(self, source: str | int) -> np.ndarray | None:
        cap = self._open_cap(source)
        try:
            if not cap.isOpened():
                return None
            ret, frame = cap.read()
            return frame if ret else None
        finally:
            cap.release()

    def yolo_describe(
        self,
        source: str | int,
        weights_path: str | None = None,
        frames: int = 10,
        delay: float = 0.2,
        conf: float = 0.6,
    ) -> str:
        wp = weights_path or settings.yolo_weights
        cap = self._open_cap(source)
        if not cap.isOpened():
            cap.release()
            return "Não foi possível acessar a câmera."

        try:
            model = self._get_model(wp)
        except FileNotFoundError:
            cap.release()
            return (
                "Camera acessivel, mas o modelo YOLO nao esta instalado em "
                f"{wp}. Baixe o modelo em Ajustes > Visao > YOLO, "
                "configure GEMINI_API_KEY para descricao visual ou adicione "
                "o arquivo de pesos no container."
            )
        except Exception:
            cap.release()
            raise
        captured = False
        instances: dict[str, list[int]] = defaultdict(list)

        try:
            for _ in range(frames):
                ret, frame = cap.read()
                if not ret:
                    continue
                captured = True
                frame = cv2.resize(frame, (1280, 720))
                results = model(frame, device=0 if self.device == "cuda" else self.device)
                names = results[0].names
                count: dict[str, int] = defaultdict(int)
                for box in results[0].boxes:
                    confidence = float(
                        box.conf[0] if hasattr(box.conf, "__len__") else box.conf
                    )
                    if confidence < conf:
                        continue
                    cls_id = int(
                        box.cls[0] if hasattr(box.cls, "__len__") else box.cls
                    )
                    count[names[cls_id]] += 1
                for label, qty in count.items():
                    instances[label].append(qty)
                time.sleep(delay)
        finally:
            cap.release()

        if not captured:
            return "Não foi possível capturar imagem da câmera."
        if not instances:
            return "Nenhum objeto foi detectado após múltiplas capturas."

        parts = []
        for label, occurrences in sorted(instances.items()):
            avg = sum(occurrences) / len(occurrences)
            parts.append("um(a) " + label if avg < 1.5 else f"múltiplos(as) {label}s")

        return "Na imagem foram detectados: " + ", ".join(parts) + "."

    @staticmethod
    def frame_to_base64(frame: np.ndarray, max_width: int | None = None, quality: int = 85) -> str:
        if max_width and frame.shape[1] > max_width:
            ratio = max_width / frame.shape[1]
            height = max(1, int(frame.shape[0] * ratio))
            frame = cv2.resize(frame, (max_width, height))
        _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
        return base64.b64encode(buffer).decode("utf-8")

    @staticmethod
    def _visual_prompt() -> str:
        return (
            "Voce e o modulo de visao do DomusMind. Analise a imagem como uma pessoa "
            "observando a camera em tempo real. Responda em portugues do Brasil. "
            "Descreva primeiro o ambiente e a disposicao geral. Se houver pessoas, "
            "descreva apenas detalhes visiveis: posicao na cena, postura, roupa aparente, "
            "objetos proximos e acao provavel. Se algum detalhe nao estiver claro, diga "
            "que nao e possivel confirmar. Nao invente identidade, genero, idade exata, "
            "intencao, texto pequeno, cores ou objetos que nao estejam visiveis. "
            "Se nao houver pessoa visivel, diga isso claramente."
        )

    async def ollama_describe(self, source: str | int, base_url: str, model_name: str) -> str:
        import httpx

        if not model_name:
            return "Modelo Ollama Vision nao configurado."

        frame = self.capture_frame(source)
        if frame is None:
            return "Nao foi possivel capturar imagem da camera."

        image_b64 = self.frame_to_base64(
            frame,
            max_width=settings.vision_ollama_max_width,
            quality=settings.vision_ollama_jpeg_quality,
        )
        async with httpx.AsyncClient(timeout=settings.vision_ollama_timeout_seconds) as client:
            url = base_url.rstrip("/") + "/api/generate"
            response = await client.post(
                url,
                json={
                    "model": model_name,
                    "prompt": self._visual_prompt(),
                    "images": [image_b64],
                    "stream": False,
                    "options": {"temperature": 0.1},
                },
            )
            response.raise_for_status()

        text = str(response.json().get("response") or "").strip()
        return text or "O modelo de visao local respondeu vazio."

    async def gemini_describe(self, source: str | int, api_key: str, model_name: str | None = None) -> str:
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.messages import HumanMessage

        frame = self.capture_frame(source)
        if frame is None:
            return "Não foi possível capturar imagem da câmera."

        image_b64 = self.frame_to_base64(frame)
        model = ChatGoogleGenerativeAI(
            model=model_name or settings.gemini_model,
            google_api_key=api_key,
        )
        response = await model.ainvoke([
            HumanMessage(content=[
                {
                    "type": "text",
                    "text": self._visual_prompt(),
                },
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"},
                },
            ])
        ])
        return str(response.content).strip()

    async def describe(
        self,
        source: str | int | None = None,
        camera_name: str | None = None,
        use_gemini: bool = True,
        db_session_factory=None,
    ) -> str:
        """Primary entry point. Resolves camera by name if provided, then uses DB config."""
        if camera_name is not None and source is not None:
            raise ValueError("Informe apenas a fonte ou o nome da câmera.")
        if source is None:
            from app.core.database import AsyncSessionLocal
            from app.repositories.room_repo import RoomRepository

            factory = db_session_factory or AsyncSessionLocal
            if camera_name is not None:
                async with factory() as db:
                    source = await RoomRepository(db).resolve_camera(camera_name)
            else:
                try:
                    async with factory() as db:
                        source = await RoomRepository(db).get_global_default_camera()
                except Exception:
                    source = None

        cfg = await _get_vision_config(db_session_factory)
        src = source if source is not None else settings.default_camera_source

        if use_gemini and cfg["provider"] == "gemini" and cfg["gemini_api_key"]:
            try:
                return await self.gemini_describe(src, cfg["gemini_api_key"], cfg["gemini_model"])
            except Exception:
                pass  # fall through to YOLO

        if cfg["provider"] == "ollama":
            try:
                return await self.ollama_describe(src, cfg["ollama_base_url"], cfg["ollama_model"])
            except Exception:
                return (
                    "Nao foi possivel analisar a imagem com Ollama Vision. "
                    "Verifique se o Ollama esta rodando, se o modelo esta instalado, se "
                    "o container consegue acessar host.docker.internal:11434 e se o modelo "
                    "responde dentro do timeout configurado."
                )

        return self.yolo_describe(
            src,
            weights_path=cfg["yolo_weights"],
            frames=cfg["yolo_frames"],
            conf=cfg["yolo_confidence"],
        )

    def mjpeg_frames(self, source: str | int):
        """Generator that yields MJPEG bytes for HTTP streaming."""
        cap = self._open_cap(source)
        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                _, buffer = cv2.imencode(".jpg", frame)
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + buffer.tobytes()
                    + b"\r\n"
                )
        finally:
            cap.release()
