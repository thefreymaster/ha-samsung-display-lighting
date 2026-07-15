"""Switch platform exposing each Samsung AC beeper as a switch entity."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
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
        SamsungAcSoundSwitch(coordinator, device_id)
        for device_id in coordinator.devices
    )


class SamsungAcSoundSwitch(
    CoordinatorEntity[SamsungAcLightCoordinator], SwitchEntity
):
    """The beeper of a Samsung AC, as an on/off switch."""

    _attr_has_entity_name = True
    _attr_name = "Sounds"
    _attr_icon = "mdi:volume-high"

    def __init__(
        self, coordinator: SamsungAcLightCoordinator, device_id: str
    ) -> None:
        super().__init__(coordinator)
        self._device_id = device_id
        label = coordinator.devices[device_id]["label"]
        self._attr_unique_id = f"{device_id}_sounds"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=label,
            manufacturer="Samsung Electronics",
        )

    @property
    def is_on(self) -> bool | None:
        return (self.coordinator.data or {}).get(self._device_id, {}).get("sound")

    @property
    def assumed_state(self) -> bool:
        return self.is_on is None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_sound(self._device_id, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_sound(self._device_id, False)
