"""Read-only entities for Works with Alexa.

A feature becomes a sensor when it reports a value and is read-only, or its
value represents action status. Connectivity feeds the reachable attribute
instead. ``features.raw_entities`` assigns writable controls to their own
platforms, independent of manufacturer, and of device category except that a
scene trigger yields nothing.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WorksWithAlexaConfigEntry
from .coordinator import WorksWithAlexaCoordinator
from .entity import (
    TEMPERATURE_UNITS,
    UNRECORDED_WITH_VALUE,
    WorksWithAlexaEntity,
    add_selected,
)
from .models import Endpoint, Feature


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WorksWithAlexaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Create one sensor per readable feature."""
    add_selected(entry, async_add_entities, "sensor", WorksWithAlexaSensor)


class WorksWithAlexaSensor(WorksWithAlexaEntity, SensorEntity):
    """One readable feature of one endpoint."""

    _wwa_kind = "sensor"
    _unrecorded_attributes = UNRECORDED_WITH_VALUE

    def __init__(
        self,
        coordinator: WorksWithAlexaCoordinator,
        endpoint: Endpoint,
        feature: Feature,
        prop: str | None = None,
    ) -> None:
        super().__init__(coordinator, endpoint, feature, prop)

        raw = feature.raw_value if isinstance(feature.raw_value, dict) else {}
        if unit := TEMPERATURE_UNITS.get((feature.scale or "").upper()):
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = unit
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif raw.get("type") == "Percentage":
            # An inventory level (a vacuum's filter or brush) measured in percent.
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif isinstance(feature.value, (int, float)):
            # Numeric, but the device never said what the number means. Publish
            # it without a device class rather than guessing a scale; the raw
            # unit is kept as an attribute so nothing is lost.
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> Any:
        """Current reading, as Alexa reports it."""
        return self.reading

    def _feature_attributes(self, feature: Feature) -> dict[str, Any]:
        # Only meaningful where the scale is undeclared; where it is declared the
        # unit is already on the entity itself.
        if feature.unit_of_measure and not feature.scale:
            return {"reported_unit": feature.unit_of_measure}
        return {}
