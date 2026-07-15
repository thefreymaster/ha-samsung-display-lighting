"""Light platform exposing each Samsung AC display as a light entity."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SamsungAcLightCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SamsungAcLightCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SamsungAcDisplayLight(coordinator, device_id)
        for device_id in coordinator.devices
    )


class SamsungAcDisplayLight(
    CoordinatorEntity[SamsungAcLightCoordinator], LightEntity
):
    """The LED display of a Samsung AC, as an on/off light."""

    _attr_supported_color_modes = {ColorMode.ONOFF}
    _attr_color_mode = ColorMode.ONOFF
    _attr_has_entity_name = True
    _attr_name = "Display light"
    _attr_icon = "mdi:led-on"

    def __init__(
        self, coordinator: SamsungAcLightCoordinator, device_id: str
    ) -> None:
        super().__init__(coordinator)
        self._device_id = device_id
        label = coordinator.devices[device_id]["label"]
        self._attr_unique_id = f"{device_id}_display_light"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=label,
            manufacturer="Samsung Electronics",
        )

    @property
    def is_on(self) -> bool | None:
        return (self.coordinator.data or {}).get(self._device_id)

    @property
    def assumed_state(self) -> bool:
        return (self.coordinator.data or {}).get(self._device_id) is None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_light(self._device_id, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_light(self._device_id, False)
