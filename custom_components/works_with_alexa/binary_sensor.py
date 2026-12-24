"""Binary sensor entities for Works with Alexa.

A ``motionSensor`` that reports a value becomes a motion binary sensor:
``DETECTED`` is on, ``NOT_DETECTED`` off, anything else unknown. Like every
reading here it is polled, and the integration does not listen for live updates,
so a short detection between two polls is not seen.
"""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WorksWithAlexaConfigEntry
from .entity import WorksWithAlexaEntity, add_selected

_MOTION_STATES = {"DETECTED": True, "NOT_DETECTED": False}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WorksWithAlexaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    add_selected(entry, async_add_entities, "binary_sensor", WorksWithAlexaMotion)


class WorksWithAlexaMotion(WorksWithAlexaEntity, BinarySensorEntity):
    """One motion sensor feature."""

    _wwa_kind = "motion"
    _attr_device_class = BinarySensorDeviceClass.MOTION

    @property
    def is_on(self) -> bool | None:
        value = self.reading
        return None if value is None else _MOTION_STATES.get(str(value).upper())
