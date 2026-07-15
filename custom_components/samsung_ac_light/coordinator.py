"""DataUpdateCoordinator for Samsung AC Display Light.

Auth strategy: instead of asking for a Personal Access Token (new PATs
expire after 24 hours), this reuses the OAuth credentials of the official
SmartThings integration via Home Assistant's OAuth2Session helper, which
also handles token refresh for us.

Command strategy: the samsungce.airConditionerLighting capability is
read-only on most RAC firmware, so commands are sent through the OCF
"execute" capability. NOTE: the payload values are intentionally
inverted on Samsung's side — sending "Light_On" turns the display OFF
and "Light_Off" turns it ON.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.config_entry_oauth2_flow import (
    OAuth2Session,
    async_get_config_entry_implementation,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import API_BASE, DOMAIN, ST_DOMAIN

_LOGGER = logging.getLogger(__name__)

# Inverted on purpose — see module docstring.
PAYLOAD_DISPLAY_ON = "Light_Off"
PAYLOAD_DISPLAY_OFF = "Light_On"

SCAN_INTERVAL = timedelta(seconds=30)


class SamsungAcLightCoordinator(DataUpdateCoordinator[dict[str, bool | None]]):
    """Polls display-light state for all discovered Samsung ACs."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
            config_entry=entry,
        )
        self.session = async_get_clientsession(hass)
        self.devices: dict[str, dict[str, Any]] = {}
        self._oauth_session: OAuth2Session | None = None

    async def _async_get_token(self) -> str:
        """Borrow a valid access token from the official SmartThings entry."""
        if self._oauth_session is None:
            st_entries = self.hass.config_entries.async_entries(ST_DOMAIN)
            if not st_entries:
                raise UpdateFailed(
                    "The official SmartThings integration is not set up"
                )
            st_entry = st_entries[0]
            implementation = await async_get_config_entry_implementation(
                self.hass, st_entry
            )
            self._oauth_session = OAuth2Session(self.hass, st_entry, implementation)
        await self._oauth_session.async_ensure_token_valid()
        return self._oauth_session.token["access_token"]

    async def _request(
        self, method: str, path: str, json: dict | None = None
    ) -> dict[str, Any]:
        token = await self._async_get_token()
        resp = await self.session.request(
            method,
            f"{API_BASE}{path}",
            headers={"Authorization": f"Bearer {token}"},
            json=json,
        )
        resp.raise_for_status()
        return await resp.json()

    async def async_discover_devices(self) -> None:
        """Find every device that looks like a Samsung AC with the execute capability."""
        data = await self._request("GET", "/devices")
        devices: dict[str, dict[str, Any]] = {}
        for dev in data.get("items", []):
            main = next(
                (c for c in dev.get("components", []) if c.get("id") == "main"), None
            )
            if main is None:
                continue
            caps = {c.get("id") for c in main.get("capabilities", [])}
            if "execute" in caps and (
                "airConditionerMode" in caps
                or "samsungce.airConditionerLighting" in caps
            ):
                devices[dev["deviceId"]] = {
                    "label": dev.get("label") or dev.get("name") or "Samsung AC",
                }
        self.devices = devices
        _LOGGER.debug("Discovered %d Samsung AC device(s)", len(devices))

    async def _async_update_data(self) -> dict[str, bool | None]:
        results: dict[str, bool | None] = {}
        for device_id in self.devices:
            try:
                status = await self._request(
                    "GET", f"/devices/{device_id}/components/main/status"
                )
            except UpdateFailed:
                raise
            except Exception as err:  # noqa: BLE001
                raise UpdateFailed(f"Error fetching status: {err}") from err
            results[device_id] = self._parse_light_state(status)
        return results

    @staticmethod
    def _parse_light_state(status: dict[str, Any]) -> bool | None:
        """Extract display light state from a component status payload."""
        # Preferred: the (read-only) lighting capability reports true state.
        lighting = (
            status.get("samsungce.airConditionerLighting", {})
            .get("lighting", {})
            .get("value")
        )
        if lighting in ("on", "off"):
            return lighting == "on"

        # Fallback: inspect the last reported "execute" payload.
        value = status.get("execute", {}).get("data", {}).get("value") or {}
        payload = value.get("payload") or {}
        options = payload.get("x.com.samsung.da.options") or []
        if PAYLOAD_DISPLAY_OFF in options:
            return False
        if PAYLOAD_DISPLAY_ON in options:
            return True
        return None

    async def async_set_light(self, device_id: str, turn_on: bool) -> None:
        """Send the (inverted) execute command, update optimistically, then verify."""
        option = PAYLOAD_DISPLAY_ON if turn_on else PAYLOAD_DISPLAY_OFF
        body = {
            "commands": [
                {
                    "component": "main",
                    "capability": "execute",
                    "command": "execute",
                    "arguments": [
                        "mode/vs/0",
                        {"x.com.samsung.da.options": [option]},
                    ],
                }
            ]
        }
        await self._request("POST", f"/devices/{device_id}/commands", json=body)

        # Optimistic state so the toggle doesn't snap back in the UI.
        if self.data is not None:
            self.data = {**self.data, device_id: turn_on}
            self.async_update_listeners()

        async def _verify_later() -> None:
            await asyncio.sleep(5)
            await self.async_request_refresh()

        self.hass.async_create_task(_verify_later())
