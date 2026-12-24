"""Agente de conversa do Assist que delega ao DomusMind Studio."""

import asyncio
from typing import Literal
import uuid

from homeassistant.components import conversation
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, intent

from . import DomusConfigEntry
from .client import DomusAuthError, DomusError
from .const import CONF_NATIVE, CONF_TERMINALS, CONF_TIMEOUT, DEFAULT_TIMEOUT, DOMAIN

OFFLINE = "Não consegui acessar o DomusMind."


async def async_setup_entry(
    hass: HomeAssistant, entry: DomusConfigEntry, async_add_entities
) -> None:
    """Cria a entidade de conversa."""
    async_add_entities([DomusConversation(entry)])


class DomusConversation(
    conversation.ConversationEntity, conversation.AbstractConversationAgent
):
    """Envia texto e origem real do Assist. Política, câmera e memória ficam no Studio."""

    _attr_has_entity_name = True
    _attr_name = "DomusMind"
    # A ponte entrega só a resposta final.
    _attr_supports_streaming = False

    def __init__(self, entry: DomusConfigEntry) -> None:
        self.entry = entry
        self._attr_unique_id = entry.entry_id

    @property
    def supported_languages(self) -> list[str] | Literal["*"]:
        """O idioma da resposta é definido no Studio."""
        return MATCH_ALL

    async def async_added_to_hass(self) -> None:
        """Registra o agente."""
        await super().async_added_to_hass()
        conversation.async_set_agent(self.hass, self.entry, self)

    async def async_will_remove_from_hass(self) -> None:
        """Retira o agente."""
        conversation.async_unset_agent(self.hass, self.entry)
        await super().async_will_remove_from_hass()

    def _origin(self, user_input: conversation.ConversationInput) -> str | None:
        """device_id informado pelo Assist. Sem ele, o do satélite; nunca o de outro."""
        if user_input.satellite_id:
            found = er.async_get(self.hass).async_get(user_input.satellite_id)
            if found and found.device_id:
                if user_input.device_id and user_input.device_id != found.device_id:
                    return None
                return found.device_id
        return user_input.device_id or ""

    async def _async_handle_message(
        self,
        user_input: conversation.ConversationInput,
        chat_log: conversation.ChatLog,
    ) -> conversation.ConversationResult:
        origin = self._origin(user_input)
        if origin is None:
            response = intent.IntentResponse(language=user_input.language)
            response.async_set_error(
                intent.IntentResponseErrorCode.FAILED_TO_HANDLE,
                "O dispositivo não corresponde ao satélite do Assist.",
            )
            return conversation.ConversationResult(response, chat_log.conversation_id)
        options = self.entry.options
        if options.get(CONF_NATIVE):
            # Só as intenções nativas do HA; não chama async_converse, logo não há recursão.
            native = await conversation.async_handle_intents(
                self.hass, user_input, chat_log
            )
            if native is not None:
                speech = native.speech.get("plain", {}).get("speech", "")
                self._remember(user_input, chat_log, speech)
                return conversation.ConversationResult(native, chat_log.conversation_id)

        body = {
            "request_id": uuid.uuid4().hex,
            "conversation_id": chat_log.conversation_id,
            "origin": origin,
            "terminal_id": options.get(CONF_TERMINALS, {}).get(origin, ""),
            "question": user_input.text[:1000],
            "locale": user_input.language,
        }
        response = intent.IntentResponse(language=user_input.language)
        more = False
        client = self.entry.runtime_data
        try:
            data = await client.ask(body, options.get(CONF_TIMEOUT, DEFAULT_TIMEOUT))
        except asyncio.CancelledError:
            self.hass.async_create_background_task(
                client.cancel(body), f"{DOMAIN} cancel"
            )
            raise
        except DomusError as err:
            if isinstance(err, DomusAuthError):
                self.entry.async_start_reauth(self.hass)
            speech = OFFLINE
            response.async_set_error(intent.IntentResponseErrorCode.UNKNOWN, speech)
        else:
            speech = str(data.get("speech") or OFFLINE)
            more = bool(data.get("needs_input"))
            if data["state"] == "failed":
                response.async_set_error(
                    intent.IntentResponseErrorCode.FAILED_TO_HANDLE, speech
                )
            else:
                response.async_set_speech(speech)
        self._remember(user_input, chat_log, speech)
        return conversation.ConversationResult(
            response, chat_log.conversation_id, continue_conversation=more
        )

    def _remember(self, user_input, chat_log, speech: str) -> None:
        chat_log.async_add_assistant_content_without_tools(
            conversation.AssistantContent(agent_id=user_input.agent_id, content=speech)
        )
