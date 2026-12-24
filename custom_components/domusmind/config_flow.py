"""Configuração pela interface: conexão, terminais e opções."""

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

try:
    import probatio as vol
except ImportError:  # versões do HA anteriores à troca de biblioteca
    import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import DomusAuthError, DomusClient, DomusError
from .const import (
    CONF_DEVICE,
    CONF_NATIVE,
    CONF_TERMINAL,
    CONF_TERMINALS,
    CONF_TIMEOUT,
    DEFAULT_TIMEOUT,
    DOMAIN,
)

SECRET = selector.TextSelector(
    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
)
SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL, default="http://studio:8011"): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
        ),
        vol.Required(CONF_TOKEN): SECRET,
    }
)


def clean_url(value: str) -> str | None:
    """Só esquema, host e porta. Nada de caminho, consulta ou credencial na URL."""
    try:
        parts = urlsplit(value.strip().rstrip("/"))
        if parts.port == 0 or parts.username is not None:
            return None
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    if parts.path or parts.query or parts.fragment:
        return None
    return f"{parts.scheme}://{parts.netloc}"


class DomusConfigFlow(ConfigFlow, domain=DOMAIN):
    """Só grava depois de um teste autenticado, sem câmera nem custo."""

    VERSION = 1

    async def _test(self, url: str, token: str) -> dict[str, str]:
        client = DomusClient(async_get_clientsession(self.hass), url, token)
        try:
            await client.ping()
        except DomusAuthError:
            return {"base": "invalid_auth"}
        except DomusError:
            return {"base": "cannot_connect"}
        return {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Primeira configuração."""
        errors: dict[str, str] = {}
        if user_input is not None:
            url, token = clean_url(user_input[CONF_URL]), user_input[CONF_TOKEN].strip()
            if url is None:
                errors["base"] = "invalid_url"
            else:
                self._async_abort_entries_match({CONF_URL: url})
                errors = await self._test(url, token)
                if not errors:
                    return self.async_create_entry(
                        title="DomusMind", data={CONF_URL: url, CONF_TOKEN: token}
                    )
        shown = {CONF_URL: user_input[CONF_URL]} if user_input else {}
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(SCHEMA, shown),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """A credencial deixou de valer."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pede a nova credencial."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            errors = await self._test(entry.data[CONF_URL], token)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_TOKEN: token}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): SECRET}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Opções."""
        return DomusOptionsFlow()


class DomusOptionsFlow(OptionsFlow):
    """Associa dispositivos do HA a terminais do Studio e ajusta o agente."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Menu."""
        menu = ["behavior", "add_terminal"]
        if self.config_entry.options.get(CONF_TERMINALS):
            menu.append("remove_terminal")
        return self.async_show_menu(step_id="init", menu_options=menu)

    def _save(self, **changes: Any) -> ConfigFlowResult:
        return self.async_create_entry(data={**self.config_entry.options, **changes})

    async def async_step_behavior(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Comandos nativos e tempo de espera."""
        if user_input is not None:
            return self._save(**user_input)
        now = self.config_entry.options
        return self.async_show_form(
            step_id="behavior",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_NATIVE, default=now.get(CONF_NATIVE, False)
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_TIMEOUT, default=now.get(CONF_TIMEOUT, DEFAULT_TIMEOUT)
                    ): vol.All(vol.Coerce(int), vol.Range(min=5, max=45)),
                }
            ),
        )

    async def async_step_add_terminal(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Liga um dispositivo a um terminal já cadastrado no Studio."""
        now = self.config_entry.options.get(CONF_TERMINALS, {})
        if user_input is not None:
            return self._save(
                **{
                    CONF_TERMINALS: {
                        **now,
                        user_input[CONF_DEVICE]: user_input[CONF_TERMINAL],
                    }
                }
            )
        client = DomusClient(
            async_get_clientsession(self.hass),
            self.config_entry.data[CONF_URL],
            self.config_entry.data[CONF_TOKEN],
        )
        try:
            terminals = (await client.ping()).get("terminals", [])
        except DomusError:
            return self.async_abort(reason="cannot_connect")
        if not terminals:
            return self.async_abort(reason="no_terminals")
        return self.async_show_form(
            step_id="add_terminal",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICE): selector.DeviceSelector(),
                    vol.Required(CONF_TERMINAL): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=[
                                selector.SelectOptionDict(value=t["id"], label=t["name"])
                                for t in terminals
                            ]
                        )
                    ),
                }
            ),
        )

    async def async_step_remove_terminal(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Desfaz a associação."""
        now = self.config_entry.options.get(CONF_TERMINALS, {})
        if user_input is not None:
            left = {d: t for d, t in now.items() if t != user_input[CONF_TERMINAL]}
            return self._save(**{CONF_TERMINALS: left})
        return self.async_show_form(
            step_id="remove_terminal",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TERMINAL): selector.SelectSelector(
                        selector.SelectSelectorConfig(options=sorted(set(now.values())))
                    )
                }
            ),
        )
