"""Config flow for Samsung AC Display Light."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN, ST_DOMAIN


class SamsungAcLightConfigFlow(ConfigFlow, domain=DOMAIN):
    """Single-instance flow that piggybacks on the SmartThings integration."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if not self.hass.config_entries.async_entries(ST_DOMAIN):
            return self.async_abort(reason="smartthings_required")

        if user_input is not None:
            return self.async_create_entry(
                title="Samsung AC Display Light", data={}
            )

        return self.async_show_form(step_id="user")
