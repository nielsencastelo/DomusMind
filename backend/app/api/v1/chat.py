import asyncio
import uuid
import tempfile
import wave
from io import BytesIO
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import agent_graph, query_graph
from app.agents.state import AgentState
from app.core.auth import is_terminal, own_session
from app.core.database import get_db
from app.core.redis import session_get
from app.core.settings import settings
from app.models.schemas import (
    AgentTestRequest,
    AgentTestResponse,
    ChatRequest,
    ChatResponse,
    HistoryItem,
    OkResponse,
    SpeechRequest,
    TranscriptionResponse,
)
from app.prompts.system_prompts import (
    FINAL_RESPONSE_SYSTEM_PROMPT,
    INTENT_SYSTEM_PROMPT,
    LIGHT_PARSE_SYSTEM_PROMPT,
    SEARCH_SUMMARY_SYSTEM_PROMPT,
    VISION_RESPONSE_SYSTEM_PROMPT,
)
from app.services.llm_router import LLMRouter

router = APIRouter(prefix="/chat", tags=["chat"])

AGENT_PROMPTS = {
    "geral": FINAL_RESPONSE_SYSTEM_PROMPT,
    "intent": INTENT_SYSTEM_PROMPT,
    "visao": VISION_RESPONSE_SYSTEM_PROMPT,
    "pesquisa": SEARCH_SUMMARY_SYSTEM_PROMPT,
    "luz": LIGHT_PARSE_SYSTEM_PROMPT,
    "memoria": FINAL_RESPONSE_SYSTEM_PROMPT,
}


async def _agent_options(agent: str) -> dict:
    try:
        from app.repositories.config_repo import ConfigRepository
        from app.core.database import AsyncSessionLocal

        async with AsyncSessionLocal() as db:
            value = await ConfigRepository(db).get("llm.agents")
        if not isinstance(value, dict):
            return {}
        config = value.get(agent) or value.get("geral") or {}
        return config if isinstance(config, dict) else {}
    except Exception:
        return {}


async def _provider_configs() -> dict:
    try:
        from app.repositories.config_repo import ConfigRepository
        from app.core.database import AsyncSessionLocal

        async with AsyncSessionLocal() as db:
            value = await ConfigRepository(db).get("llm.providers")
        return value if isinstance(value, dict) else {}
    except Exception:
        return {}


def _provider_chain(primary: str | None, fallback: object) -> list[str] | None:
    providers: list[str] = []
    if primary:
        providers.append(primary)
    if isinstance(fallback, list):
        providers.extend(str(item).strip().lower() for item in fallback if str(item).strip())
    return providers or None


def _default_model(provider: str, provider_configs: dict) -> str | None:
    config = provider_configs.get(provider)
    if isinstance(config, dict) and config.get("default_model"):
        return str(config["default_model"])
    defaults = {
        "local": settings.local_model,
        "gemini": settings.gemini_model,
        "openai": settings.openai_model,
        "claude": settings.claude_model,
    }
    return defaults.get(provider)


class AudioConfigOut(BaseModel):
    audio_sample_rate: int
    whisper_model: str
    whisper_compute_type: str
    tts_model_name: str
    tts_speaker_wav: str
    tts_language: str
    tts_voice_ready: bool


class AudioConfigIn(BaseModel):
    audio_sample_rate: int | None = None
    whisper_model: str | None = None
    whisper_compute_type: str | None = None
    tts_model_name: str | None = None
    tts_speaker_wav: str | None = None
    tts_language: str | None = None


async def _audio_config(db: AsyncSession) -> AudioConfigOut:
    from app.repositories.config_repo import ConfigRepository

    repo = ConfigRepository(db)
    sample_rate = await repo.get("audio.sample_rate")
    whisper_model = await repo.get("audio.whisper_model")
    whisper_compute_type = await repo.get("audio.whisper_compute_type")
    tts_model_name = await repo.get("audio.tts_model_name")
    tts_speaker_wav = await repo.get("audio.tts_speaker_wav")
    tts_language = await repo.get("audio.tts_language")
    speaker_wav = str(tts_speaker_wav or settings.tts_speaker_wav)

    return AudioConfigOut(
        audio_sample_rate=int(sample_rate) if sample_rate is not None else settings.audio_sample_rate,
        whisper_model=str(whisper_model or settings.whisper_model),
        whisper_compute_type=str(whisper_compute_type or settings.whisper_compute_type),
        tts_model_name=str(tts_model_name or settings.tts_model_name),
        tts_speaker_wav=speaker_wav,
        tts_language=str(tts_language or settings.tts_language),
        tts_voice_ready=Path(speaker_wav).exists(),
    )


def _wav_response(pcm: bytes, sample_rate: int) -> Response:
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(pcm)
    return Response(content=buffer.getvalue(), media_type="audio/wav")


@router.post("", response_model=ChatResponse)
async def chat(payload: ChatRequest, request: Request):
    """Process a text message through the LangGraph agent pipeline."""
    return await _chat_response(payload, agent_graph, request)


@router.post("/query", response_model=ChatResponse)
async def chat_query(payload: ChatRequest, request: Request):
    """Text queries with no device control or camera access."""
    return await _chat_response(payload, query_graph, request)


async def _person(conn):
    """Quem fala. Com o acesso desligado, a pessoa pode ter entrado mesmo assim."""
    from app.core.auth import identify

    try:
        return await identify(conn)
    except Exception:
        return None


async def _ready_answer(who, message: str, tz: str | None) -> tuple[str, str] | None:
    """Memória e “O que aconteceu no quintal?” respondem por regras. Não vão ao modelo nem ficam na conversa salva."""
    from zoneinfo import ZoneInfo

    from app.core.database import AsyncSessionLocal
    from app.core.errors import ApiError
    from app.services import facts, history
    from app.services.history_query import history_language

    if who is None:
        return None
    if facts.command(message):
        try:
            async with AsyncSessionLocal() as db:
                if answer := await facts.chat(db, who, message):
                    return "memoria", answer
        except ApiError as exc:
            return "memoria", exc.message
        except Exception:
            return "memoria", "Não foi possível acessar as memórias agora. Nada foi alterado."
    lang = history_language(message)
    if not lang:
        return None
    try:
        async with AsyncSessionLocal() as db:
            found = await history.ask(db, who, message, ZoneInfo(tz or settings.home_timezone), lang, chat=True)
        return ("historico", found["answer"]) if found else None
    except ApiError as exc:
        return ("historico", exc.message) if exc.code == "source_unavailable" else None
    except Exception:
        return None


async def _chat_response(payload: ChatRequest, graph, request: Request) -> ChatResponse:
    session_id = own_session(request, payload.session_id)
    who = await _person(request)
    if ready := await _ready_answer(who, payload.message, payload.timezone):
        kind, answer = ready
        return ChatResponse(session_id=payload.session_id, intent=kind, response=answer, provider_used=kind, history=[])
    initial_state: AgentState = {
        "session_id": session_id,
        "user_input": payload.message,
        "no_memory": is_terminal(request),
        "person": who,
        "intent": "",
        "vision_context": None,
        "search_results": None,
        "ha_result": None,
        "memory_context": None,
        "short_term_history": [],
        "final_response": None,
        "provider_used": "",
        "error": None,
    }

    try:
        result: AgentState = await graph.ainvoke(initial_state)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Falha ao processar a mensagem.") from exc

    history = await session_get(session_id)
    history_items = [HistoryItem(role=h["role"], content=h["content"]) for h in history]

    return ChatResponse(
        session_id=payload.session_id,
        intent=result.get("intent", "outro"),
        response=result.get("final_response", ""),
        provider_used=result.get("provider_used", ""),
        history=history_items,
    )


@router.post("/test-agent", response_model=AgentTestResponse)
async def test_agent(payload: AgentTestRequest):
    router_ = LLMRouter()
    options = await _agent_options(payload.agent)
    provider_configs = await _provider_configs()
    configured_provider = str(options.get("provider") or "").strip().lower() or None
    provider = payload.provider or configured_provider
    providers = [payload.provider] if payload.provider else _provider_chain(provider, options.get("fallback"))
    model = payload.model or str(options.get("model") or "").strip() or None
    temperature = payload.temperature if payload.temperature is not None else float(options.get("temperature", 0.2))
    system = AGENT_PROMPTS[payload.agent]
    message = payload.message
    vision_context: str | None = None
    search_context: str | None = None

    if payload.agent == "memoria":
        message = f"Teste de memoria/RAG sem gravar conversa:\n{payload.message}"
    elif payload.agent == "visao":
        try:
            from app.services.vision_service import VisionService, _get_vision_config

            vision_cfg = await _get_vision_config()
            raw_context = await VisionService().describe()
            visual_model = (
                vision_cfg.get("gemini_model")
                if vision_cfg.get("provider") == "gemini"
                else vision_cfg.get("ollama_model")
                if vision_cfg.get("provider") == "ollama"
                else vision_cfg.get("yolo_weights")
            )
            vision_context = (
                f"Provider visual: {vision_cfg.get('provider')} | modelo/pesos: {visual_model}\n"
                f"Resultado: {raw_context}"
            )
        except Exception as exc:
            vision_context = f"Erro ao acessar camera: {exc}"
        message = (
            f"Comando: {payload.message}\n\n"
            "Contexto real retornado pelo modulo de visao:\n"
            f"{vision_context}"
        )
    elif payload.agent == "pesquisa":
        try:
            from app.services.search_service import SearchService

            search_context = SearchService().search_and_format(payload.message)
        except Exception as exc:
            search_context = f"Erro na busca: {exc}"
        message = (
            f"Comando: {payload.message}\n\n"
            "Resultados reais da pesquisa web:\n"
            f"{search_context}"
        )

    try:
        messages = router_.build_messages(message, system_prompt=system)
        response, provider = await router_.ainvoke(
            messages,
            providers=providers,
            temperature=temperature,
            model_override=model,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return AgentTestResponse(
        agent=payload.agent,
        provider_used=provider,
        response=response,
        model_used=model or _default_model(provider, provider_configs),
        vision_context=vision_context,
        search_context=search_context,
    )


@router.websocket("/ws/{session_id}")
async def chat_ws(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for streaming LLM responses token-by-token.
    Client sends: {"message": "..."}
    Server sends: {"type": "token"|"done"|"error", "data": "..."}
    """
    await websocket.accept()

    try:
        while True:
            data = await websocket.receive_json()
            message = data.get("message", "").strip()
            if not message:
                continue

            who = await _person(websocket)
            if settings.auth_required and (who is None or who.role == "terminal"):
                await websocket.close(1008)  # the access ended while the page was open
                return
            if ready := await _ready_answer(who, message, data.get("timezone")):
                kind, answer = ready
                await websocket.send_json({"type": "token", "data": answer})
                await websocket.send_json({"type": "done", "data": {"intent": kind, "provider": kind}})
                continue

            # Run classification + context gathering (non-streaming part)
            initial_state: AgentState = {
                "session_id": own_session(websocket, session_id),
                "user_input": message,
                "no_memory": False,
                "person": who,
                "intent": "",
                "vision_context": None,
                "search_results": None,
                "ha_result": None,
                "memory_context": None,
                "short_term_history": [],
                "final_response": None,
                "provider_used": "",
                "error": None,
            }

            try:
                result: AgentState = await agent_graph.ainvoke(initial_state)
                response_text = result.get("final_response", "")

                # Stream the response word by word to simulate token streaming
                words = response_text.split()
                for i, word in enumerate(words):
                    token = word + (" " if i < len(words) - 1 else "")
                    await websocket.send_json({"type": "token", "data": token})

                await websocket.send_json({
                    "type": "done",
                    "data": {
                        "intent": result.get("intent", ""),
                        "provider": result.get("provider_used", ""),
                    },
                })
            except Exception as exc:
                await websocket.send_json({"type": "error", "data": str(exc)})

    except WebSocketDisconnect:
        pass


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe():
    """Capture microphone audio and return transcription."""
    try:
        from app.services.audio_service import AudioService
        audio = AudioService()
        text = audio.capture_and_transcribe()
        return TranscriptionResponse(ok=True, text=text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/transcribe-file", response_model=TranscriptionResponse)
async def transcribe_file(
    file: UploadFile = File(...),
    language: str = Form("pt"),
    db: AsyncSession = Depends(get_db),
):
    """Transcribe audio recorded in the browser."""
    suffix = Path(file.filename or "audio.webm").suffix or ".webm"
    tmp_path = ""
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=422, detail="Arquivo de audio vazio.")

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        from app.repositories.room_repo import RoomRepository
        from app.services.audio_service import AudioService
        from app.services.vocabulary import hotwords

        cfg = await _audio_config(db)
        audio = AudioService(
            sample_rate=cfg.audio_sample_rate,
            model_name=cfg.whisper_model,
            compute_type=cfg.whisper_compute_type,
        )
        rooms = await RoomRepository(db).get_all()
        words = hotwords(n for r in rooms for n in (r.friendly_name or r.name, *(x.name for x in (*r.devices, *r.cameras))))
        text = await asyncio.to_thread(audio.transcribe_file, tmp_path, language=language, hotwords=words)
        return TranscriptionResponse(ok=True, text=text)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)


@router.post("/speech", response_model=OkResponse)
async def speak(payload: SpeechRequest):
    """Convert text to speech and play on server speaker."""
    try:
        from app.services.speech_service import SpeechService
        svc = SpeechService()
        svc.speak(payload.text)
        return OkResponse(ok=True, message="Áudio reproduzido com sucesso.")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/speech-audio")
async def speech_audio(payload: SpeechRequest, db: AsyncSession = Depends(get_db)):
    """Convert text to a WAV response for browser playback."""
    try:
        from app.services.speech_service import SpeechService

        cfg = await _audio_config(db)
        svc = SpeechService(
            model_name=cfg.tts_model_name,
            speaker_wav=cfg.tts_speaker_wav,
            language=cfg.tts_language,
        )
        pcm, sample_rate = svc.synthesize_to_bytes(payload.text)
        return _wav_response(pcm, sample_rate)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/audio/config", response_model=AudioConfigOut)
async def get_audio_config(db: AsyncSession = Depends(get_db)):
    return await _audio_config(db)


@router.post("/audio/config", response_model=AudioConfigOut)
async def set_audio_config(payload: AudioConfigIn, db: AsyncSession = Depends(get_db)):
    from app.repositories.config_repo import ConfigRepository

    repo = ConfigRepository(db)
    if payload.audio_sample_rate is not None:
        await repo.set("audio.sample_rate", payload.audio_sample_rate, "Taxa de amostragem do audio")
    if payload.whisper_model is not None:
        await repo.set("audio.whisper_model", payload.whisper_model, "Modelo faster-whisper")
    if payload.whisper_compute_type is not None:
        await repo.set("audio.whisper_compute_type", payload.whisper_compute_type, "Compute type do Whisper")
    if payload.tts_model_name is not None:
        await repo.set("audio.tts_model_name", payload.tts_model_name, "Modelo TTS")
    if payload.tts_speaker_wav is not None:
        await repo.set("audio.tts_speaker_wav", payload.tts_speaker_wav, "Audio de referencia da voz")
    if payload.tts_language is not None:
        await repo.set("audio.tts_language", payload.tts_language, "Idioma do TTS")
    return await _audio_config(db)


@router.get("/history/{session_id}")
async def get_history(session_id: str, request: Request, limit: int = 50):
    """Retrieve conversation history for a session from PostgreSQL."""
    try:
        from app.core.database import AsyncSessionLocal
        from app.repositories.conversation_repo import ConversationRepository

        async with AsyncSessionLocal() as db:
            repo = ConversationRepository(db)
            rows = await repo.get_by_session(own_session(request, session_id), limit=limit)

        return [
            {"role": r.role, "content": r.content, "created_at": r.created_at}
            for r in rows
        ]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
