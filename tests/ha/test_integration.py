"""T04, T05, T06, T07, T15: integração no Home Assistant real, com o Studio real via HTTP."""

import asyncio
from unittest.mock import Mock

from conftest import KITCHEN, OFFICE, TOKEN
from followup import Terminal
from homeassistant import config_entries
from homeassistant.components import assist_pipeline, conversation
from homeassistant.components.assist_pipeline import PipelineEventType as Ev
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import Context
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.domusmind.const import DOMAIN

AGENT = "conversation.domusmind"


async def load(hass, studio, **options):
    assert await async_setup_component(hass, "homeassistant", {})
    entry = MockConfigEntry(
        domain=DOMAIN, title="DomusMind", data={"url": studio, "token": TOKEN}, options=options
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def ask(hass, text, device=OFFICE, conv=None):
    return await conversation.async_converse(
        hass, text, conv, Context(), language="pt-BR", agent_id=AGENT, device_id=device
    )


def said(result):
    return result.response.speech["plain"]["speech"]


async def test_config_flow(hass, studio, control):
    assert await async_setup_component(hass, "homeassistant", {})
    start = lambda: hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    flow = await start()
    assert flow["type"] is FlowResultType.FORM
    step = lambda **k: hass.config_entries.flow.async_configure(flow["flow_id"], k)
    for invalid in ("http://[", "http://studio:abc", "http://:pass@studio"):
        assert (await step(url=invalid, token=TOKEN))["errors"] == {"base": "invalid_url"}
    assert (await step(url=studio + "/x", token=TOKEN))["errors"] == {"base": "invalid_url"}
    assert (await step(url=studio, token="errado" * 8))["errors"] == {"base": "invalid_auth"}
    assert (await step(url="http://127.0.0.1:9", token=TOKEN))["errors"] == {"base": "cannot_connect"}
    done = await step(url=studio + "/", token=TOKEN)
    assert done["type"] is FlowResultType.CREATE_ENTRY and done["data"]["url"] == studio
    await hass.async_block_till_done()
    flow = await start()
    assert (await step(url=studio, token=TOKEN))["reason"] == "already_configured"
    assert control("calls")["chat"] == 0  # o teste de conexão não usa câmera nem modelo


async def test_load_ask_unload(hass, studio, control):
    entry = await load(hass, studio)
    result = await ask(hass, "O que você vê no escritório?")
    assert said(result) == "Vejo uma caixa."
    assert control("calls")["events"][-1]["camera"] == "esc"
    assert said(await ask(hass, "Quanto é sete vezes oito?")) == "Vejo uma caixa."
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert not [t for t in asyncio.all_tasks() if DOMAIN in t.get_name()]


async def test_origin_comes_from_assist(hass, studio, control):
    await load(hass, studio)
    for device in (None, "9" * 32):
        result = await ask(hass, "O que você vê?", device)
        assert result.response.error_code == "failed_to_handle"
    assert control("calls")["chat"] == 0
    one, two = await asyncio.gather(
        ask(hass, "O que você vê?", OFFICE), ask(hass, "O que você vê?", KITCHEN)
    )
    assert one.conversation_id != two.conversation_id
    cameras = {e["terminal"]: e["camera"] for e in control("calls")["events"] if "camera" in e}
    assert cameras == {"t-esc": "esc", "t-coz": "coz"}


async def test_wrong_link_is_refused(hass, studio, control):
    """A associação feita no HA não vale se o Studio tem outra origem para o terminal."""
    await load(hass, studio, terminals={KITCHEN: "t-esc"})
    assert (await ask(hass, "O que você vê?", KITCHEN)).response.error_code == "failed_to_handle"
    assert control("calls")["chat"] == 0


async def test_cancel_reaches_studio(hass, studio, control):
    await load(hass, studio)
    await hass.async_add_executor_job(control, "slow/1.5")
    task = asyncio.create_task(ask(hass, "O que você vê?"))
    await asyncio.sleep(0.5)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(0.3)
    assert (await hass.async_add_executor_job(control, "calls"))["states"] == ["cancelled"]


async def test_bridge_off_asks_new_credential(hass, studio, control):
    entry = await load(hass, studio)
    control("off")
    assert said(await ask(hass, "oi")) == "Não consegui acessar o DomusMind."
    await hass.async_block_till_done()
    assert any(f["context"]["source"] == "reauth" for f in hass.config_entries.flow.async_progress())
    control("reset")
    assert entry.state is ConfigEntryState.LOADED


async def test_options_link_terminal(hass, studio, control):
    entry = await load(hass, studio)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["type"] is FlowResultType.MENU
    flow = await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "add_terminal"})
    done = await hass.config_entries.options.async_configure(flow["flow_id"], {"device": OFFICE, "terminal": "t-esc"})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["terminals"] == {OFFICE: "t-esc"}
    assert said(await ask(hass, "O que você vê?")) == "Vejo uma caixa."


async def test_native_commands_without_recursion(hass, studio, control):
    await load(hass, studio, native_commands=True)
    result = await ask(hass, "que horas são")
    assert result.response.intent is not None
    assert control("calls")["chat"] == 0
    await ask(hass, "Quanto é sete vezes oito?")
    assert control("calls")["chat"] == 1


# --------------------------------------------------------- pipeline do Assist


async def pipeline(hass, terminal, text, conv, device=OFFICE, prefer_local=False):
    """Um turno pelo pipeline real, a partir do texto, com eventos traduzidos como no ESPHome."""
    pipe = next(iter(assist_pipeline.async_get_pipelines(hass)))
    await assist_pipeline.async_update_pipeline(
        hass, pipe, conversation_engine=AGENT, conversation_language="pt-BR",
        language="pt-BR", prefer_local_intents=prefer_local, stt_engine=None, tts_engine=None)
    pipe = next(iter(assist_pipeline.async_get_pipelines(hass)))
    out = {}

    def on_event(event):
        if event.type is Ev.RUN_START:
            terminal.on_event("RUN_START")
            terminal.on_event("WAKE_WORD_END")
            terminal.on_event("STT_END", {"text": text})
        elif event.type is Ev.INTENT_END:
            o = event.data["intent_output"]
            out.update(o)
            terminal.on_event("INTENT_END", {"conversation_id": o["conversation_id"],
                                             "continue_conversation": str(int(o["continue_conversation"]))})
            terminal.on_event("TTS_START", {"text": o["response"]["speech"]["plain"]["speech"]})
        elif event.type is Ev.ERROR:
            terminal.on_event("ERROR", event.data)
        elif event.type is Ev.RUN_END:
            terminal.on_event("RUN_END")

    await run_text(hass, pipe, text, conv, device, on_event)
    return out


async def run_text(hass, pipe, text, conv, device, on_event, *, audio=False):
    from homeassistant.components.assist_pipeline import pipeline as pl
    from homeassistant.helpers import chat_session

    with chat_session.async_get_chat_session(hass, conv) as session:
        run = pl.PipelineInput(
            session=session, device_id=device, intent_input=text,
            run=pl.PipelineRun(hass, context=Context(), pipeline=pipe,
                               start_stage=pl.PipelineStage.INTENT, end_stage=pl.PipelineStage.TTS if audio else pl.PipelineStage.INTENT,
                               event_callback=on_event))
        await run.validate()
        await run.execute()


async def test_follow_up_as_echo_dot_assist(hass, studio, control):
    """Pergunta que volta ao usuário: o próximo turno não espera a palavra de ativação."""
    await load(hass, studio)
    assert await async_setup_component(hass, "assist_pipeline", {})
    control("two-cameras")
    echo = Terminal()
    first = await pipeline(hass, echo, "O que você vê?", None)
    assert echo.flags == [3, 1] and echo.last_reply.startswith("Qual câmera")
    second = await pipeline(hass, echo, "na cozinha", first["conversation_id"])
    assert echo.flags == [3, 1, 3]
    assert (echo.last_heard, echo.last_reply) == ("na cozinha", "Vejo uma caixa.")
    assert second["conversation_id"] == first["conversation_id"]
    assert control("calls")["events"][-1]["camera"] == "coz"


async def test_failed_bridge_does_not_storm(hass, studio, control):
    await load(hass, studio)
    assert await async_setup_component(hass, "assist_pipeline", {})
    control("off")
    echo = Terminal()
    for _ in range(3):
        await pipeline(hass, echo, "oi", None)
    assert echo.flags == [3] * 4 and echo.waits == []


async def test_sentence_trigger_is_not_processed_twice(hass, studio, control):
    """YAML v1 e agente juntos: a frase cadastrada fica só com a automação."""
    await load(hass, studio)
    assert await async_setup_component(hass, "assist_pipeline", {})
    assert await async_setup_component(hass, "automation", {"automation": {
        "triggers": [{"trigger": "conversation", "command": ["verifique a câmera"]}],
        "actions": [{"set_conversation_response": "pela automação"}]}})
    await hass.async_block_till_done()
    echo = Terminal()
    await pipeline(hass, echo, "verifique a câmera", None)
    assert echo.last_reply == "pela automação" and control("calls")["chat"] == 0


async def test_conflicting_satellite_is_refused(hass, studio, control):
    from homeassistant.helpers import device_registry as dr, entity_registry as er

    entry = await load(hass, studio)
    other = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "other")}
    )
    satellite = er.async_get(hass).async_get_or_create(
        "assist_satellite", "test", "satellite", device_id=other.id
    )
    result = await conversation.async_converse(
        hass, "O que você vê?", None, Context(), language="pt-BR", agent_id=AGENT,
        device_id=OFFICE, satellite_id=satellite.entity_id,
    )
    assert result.response.error_code == "failed_to_handle"
    assert control("calls")["chat"] == 0


async def test_tts_return_channels(hass, studio, control, monkeypatch):
    """Pipeline real até TTS_END. Apenas o gerador de mídia é sintético."""
    from homeassistant.components import tts

    await load(hass, studio)
    assert await async_setup_component(hass, "assist_pipeline", {})
    pipe = next(iter(assist_pipeline.async_get_pipelines(hass)))
    await assist_pipeline.async_update_pipeline(
        hass, pipe, conversation_engine=AGENT, conversation_language="pt-BR",
        language="pt-BR", prefer_local_intents=False, stt_engine=None,
        tts_engine="tts.synthetic", tts_language="pt-BR",
    )
    pipe = next(iter(assist_pipeline.async_get_pipelines(hass)))
    streams = {}

    def create_stream(*args, **kwargs):
        token = f"test{len(streams)}"
        streams[token] = Mock(
            engine="tts.synthetic", supports_streaming_input=False, token=token,
            url=f"/audio/{token}", media_source_id=token, content_type="audio/wav",
        )
        return streams[token]

    monkeypatch.setattr(tts, "async_create_stream", create_stream)

    async def turn(device, text):
        output = {}
        def on_event(event):
            if event.type == Ev.TTS_START:
                output["text"] = event.data["tts_input"]
            if event.type == Ev.TTS_END:
                output.update(event.data["tts_output"])

        await run_text(hass, pipe, text, None, device, on_event, audio=True)
        streams[output["token"]].async_set_message.assert_called_once_with(output["text"])
        return output

    office, kitchen = await asyncio.gather(
        turn(OFFICE, "O que você vê no escritório?"), turn(KITCHEN, "E agora?")
    )
    assert office["text"] == "Vejo uma caixa."
    assert "Não há consulta" in kitchen["text"]
    assert office["url"] != kitchen["url"]
