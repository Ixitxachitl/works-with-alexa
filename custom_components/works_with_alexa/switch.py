"""Switch entities for Works with Alexa.

An endpoint's ``power`` becomes a switch named "Power" wherever it accepts both
``turnOn`` and ``turnOff``, whatever the device is -- a fan's on/off, the
Roborock's start/stop of a clean. Every writable ``toggle`` feature becomes a
switch too, under Alexa's own label: the Window Fan's "Auto", the Dreo fans'
"Mute" and "Display Auto Off". Nothing is assembled here; a whole fan is built
from these entities in kitbash.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WorksWithAlexaConfigEntry
from .entity import WorksWithAlexaEntity, add_selected

_SWITCH_STATES = {"ON": True, "OFF": False}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WorksWithAlexaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    add_selected(entry, async_add_entities, "switch", WorksWithAlexaSwitch)


class WorksWithAlexaSwitch(WorksWithAlexaEntity, SwitchEntity):
    """One writable toggle feature, or an endpoint's power."""

    _wwa_kind = "switch"

    @property
    def is_on(self) -> bool | None:
        """``ON`` is on and ``OFF`` is off; any other value Alexa sends is unknown."""
        value = self.reading
        return None if value is None else _SWITCH_STATES.get(str(value).upper())

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.async_control("turnOn", {}, assume="ON")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.async_control("turnOff", {}, assume="OFF")
