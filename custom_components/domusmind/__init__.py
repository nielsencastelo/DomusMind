"""Integração DomusMind: leva as conversas do Assist à ponte de voz do Studio."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TOKEN, CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import DomusAuthError, DomusClient, DomusError

PLATFORMS = [Platform.CONVERSATION]

type DomusConfigEntry = ConfigEntry[DomusClient]


async def async_setup_entry(hass: HomeAssistant, entry: DomusConfigEntry) -> bool:
    """Confere a ponte e cria o agente."""
    client = DomusClient(
        async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_TOKEN]
    )
    try:
        await client.ping()
    except DomusAuthError as err:
        raise ConfigEntryAuthFailed("Credencial recusada pelo Studio") from err
    except DomusError as err:
        raise ConfigEntryNotReady("Studio indisponível") from err
    entry.runtime_data = client
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload(hass: HomeAssistant, entry: DomusConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: DomusConfigEntry) -> bool:
    """Remove o agente."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
