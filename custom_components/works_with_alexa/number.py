"""Number entities for Works with Alexa.

Every writable ``range`` feature becomes a number -- the Window Fan's "Set
Temperature" (60..90 step 1, unit "Degrees" with no Celsius/Fahrenheit
discriminator, ref/07), the Dreo fans' speed ranges, the SmartDrape's "Opening"
0..100 Percent. The bounds come from the device's own supportedRange, never from
a constant -- they are device-specific.

Brightness, colour temperature, percentage and power level become numbers
with Alexa's fixed bounds (``features.FIXED_RANGES``): the device declares none.
A colour becomes three numbers, hue, saturation and brightness, written
together.

A thermostat's setpoints become numbers too, one per setpoint the device
reports (target, lower, upper), so the companion integration kitbash can
assemble a climate from them. Those writes were verified from Home Assistant on
an ecobee on 2026-10-21.
"""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Any

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberMode,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WorksWithAlexaConfigEntry
from .coordinator import WorksWithAlexaCoordinator
from .entity import (
    TEMPERATURE_UNITS,
    UNRECORDED_WITH_VALUE,
    WorksWithAlexaEntity,
    add_selected,
)
from .features import COLOR_BOUNDS, FIXED_RANGES, SET_COLOR, SET_TARGET_SETPOINT
from .models import Endpoint, Feature

# A setpoint's bounds are Alexa's allowed range when the device sends one
# (`Endpoint.setpoint_bounds`), else this fallback; the step is always from
# here. Wide enough for frost protection and a hot shower; the device rejects
# what it cannot do.
_SETPOINT_BOUNDS = {
    UnitOfTemperature.FAHRENHEIT: (40.0, 120.0, 1.0),
    UnitOfTemperature.CELSIUS: (5.0, 50.0, 0.1),
    UnitOfTemperature.KELVIN: (278.0, 323.0, 0.1),
}

# A range setpoint travels as a pair on the wire (Smart Home API
# SetTargetTemperature), so writing one half sends the other half unchanged.
_SETPOINT_PAIR = {"lowerSetpoint": "upperSetpoint", "upperSetpoint": "lowerSetpoint"}


def _on_steps(low: float, high: float, step: float) -> tuple[float, float] | None:
    """A range moved inward onto the step grid, or ``None`` if no step fits.

    A range converted between scales comes out off the grid and with float
    noise (45 degF is 7.2222 degC); rounding inward keeps every offered value
    inside what Alexa allows.
    """
    digits = max(0, -Decimal(str(step)).as_tuple().exponent)
    low = round(math.ceil(round(low / step, 6)) * step, digits)
    high = round(math.floor(round(high / step, 6)) * step, digits)
    return (low, high) if low <= high else None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WorksWithAlexaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    add_selected(
        entry, async_add_entities, "number",
        WorksWithAlexaNumber,
        WorksWithAlexaFixedRangeNumber,
        WorksWithAlexaColorComponent,
        WorksWithAlexaSetpoint,
    )


class _RawNumber(WorksWithAlexaEntity, NumberEntity):
    """What every number here shares: a box, Alexa's value as its state, and bounds."""

    _attr_mode = NumberMode.BOX
    _unrecorded_attributes = UNRECORDED_WITH_VALUE

    def _set_bounds(self, low: float, high: float, step: float) -> None:
        self._attr_native_min_value = low
        self._attr_native_max_value = high
        self._attr_native_step = step

    @property
    def native_value(self) -> float | None:
        """Current value as Alexa reports it, even below the minimum while off.

        ``None`` when there is no reading or it is not numeric.
        """
        try:
            return float(self.reading)
        except (TypeError, ValueError):
            return None


class WorksWithAlexaNumber(_RawNumber):
    """One writable range feature."""

    _wwa_kind = "range"

    def __init__(
        self,
        coordinator: WorksWithAlexaCoordinator,
        endpoint: Endpoint,
        feature: Feature,
        prop: str | None = None,
    ) -> None:
        super().__init__(coordinator, endpoint, feature, prop)
        # Deliberately no device class or unit: "Degrees" carries no scale, and
        # guessing one would misreport the value outright (ref/07 Q3).
        self._set_bounds(feature.minimum, feature.maximum, feature.step or 1)

    async def async_set_native_value(self, value: float) -> None:
        # The API echoes back what it accepted; send an int where the step is
        # whole, since that is the shape confirmed against the device.
        payload = int(value) if float(value).is_integer() else value
        await self.async_control(
            "setRangeValue", {"rangeValue": payload}, assume=payload
        )


class WorksWithAlexaFixedRangeNumber(_RawNumber):
    """One writable value on Alexa's fixed scale: brightness, colour temperature,
    percentage or power level.

    Written as ``{<property>: int}`` with the feature's set operation, the
    bare-property-name rule. Alexa accepted ``setBrightness`` and
    ``setColorTemperature`` live (2026-11-08); ``setPercentage`` and
    ``setPowerLevel`` follow Alexa's documentation and are not yet proven.
    """

    _wwa_kind = "fixed_range"

    def __init__(
        self,
        coordinator: WorksWithAlexaCoordinator,
        endpoint: Endpoint,
        feature: Feature,
        prop: str | None = None,
    ) -> None:
        super().__init__(coordinator, endpoint, feature, prop)
        self._fixed = FIXED_RANGES[feature.name]
        self._set_bounds(self._fixed.minimum, self._fixed.maximum, self._fixed.step)
        self._attr_native_unit_of_measurement = self._fixed.unit

    async def async_set_native_value(self, value: float) -> None:
        payload = round(value)
        await self.async_control(
            self._fixed.operation, {self._fixed.payload_key: payload}, assume=payload
        )


class WorksWithAlexaColorComponent(_RawNumber):
    """One component of a colour feature: hue, saturation or brightness, raw.

    ``setColor`` takes all three at once as ``{"color": {hue, saturation,
    brightness}}``, so a write sends the other two components' values as their
    own entities read them: an unconfirmed write to one is sent, not the polled
    value it replaced. Like a setpoint, a component shows what Alexa reports
    even while the device is off: a bulb that is off keeps reporting its last
    colour (2026-11-07). Alexa accepted this payload live (2026-11-08), and a
    hue or saturation write reads back; a bulb may go on reporting a colour
    brightness of 1.0 after accepting another, and the entity shows that.
    """

    _wwa_kind = "color"

    def __init__(
        self,
        coordinator: WorksWithAlexaCoordinator,
        endpoint: Endpoint,
        feature: Feature,
        prop: str,
    ) -> None:
        super().__init__(coordinator, endpoint, feature, prop)
        self._set_bounds(*COLOR_BOUNDS[prop])

    def _reported(self) -> Any:
        feature = self.feature
        return None if feature is None else feature.color_component(self._prop)

    def _as_sent(self, feature: Feature) -> Any:
        # The three components share one property. A dict is its known shape, so
        # a component missing from it was not sent; any other shape is shown whole.
        color = feature.properties.get("colorStateValue")
        return None if isinstance(color, dict) else color

    async def async_set_native_value(self, value: float) -> None:
        color: dict[str, float] = {}
        for name, component in self.siblings.items():
            current = value if component is self else component.native_value
            if current is None:
                # Sending a guess would change the light; refuse instead.
                raise HomeAssistantError(
                    f"{SET_COLOR} needs the colour's {name}, which Alexa has not reported"
                )
            color[name] = current
        await self.async_control(SET_COLOR, {"color": color}, assume=value)


class WorksWithAlexaSetpoint(_RawNumber):
    """One setpoint of a thermostat feature, raw.

    Written with ``setTargetSetpoint`` keyed on the property name -- the rule
    every confirmed write follows (ref/07) -- carrying ``{value, scale}`` in the
    scale the device reports in. Verified from Home Assistant on an ecobee on
    2026-10-21: lower and upper writes were confirmed by the next poll. A
    target write in AUTO moved both lower and upper on the device, and the
    target itself was not reported back.
    """

    _wwa_kind = "setpoint"
    _attr_device_class = NumberDeviceClass.TEMPERATURE

    def __init__(
        self,
        coordinator: WorksWithAlexaCoordinator,
        endpoint: Endpoint,
        feature: Feature,
        prop: str,
    ) -> None:
        super().__init__(coordinator, endpoint, feature, prop)
        self._scale = feature.scale_of(prop)
        unit = TEMPERATURE_UNITS.get(self._scale, UnitOfTemperature.CELSIUS)
        self._attr_native_unit_of_measurement = unit
        low, high, step = _SETPOINT_BOUNDS.get(unit, _SETPOINT_BOUNDS[UnitOfTemperature.CELSIUS])
        if (alexa := endpoint.setpoint_bounds(feature, prop)) is not None:
            low, high = _on_steps(*alexa, step) or (low, high)
        self._set_bounds(low, high, step)

    async def async_set_native_value(self, value: float) -> None:
        payload = {self._prop: {"value": value, "scale": self._scale}}
        # The other half is read through its own entity, so an unconfirmed
        # write to it is sent, not the polled value it replaced.
        pair = self.siblings.get(_SETPOINT_PAIR.get(self._prop))
        if pair is not None and (current := pair.native_value) is not None:
            payload[pair._prop] = {"value": current, "scale": self._scale}
        await self.async_control(
            SET_TARGET_SETPOINT, payload, assume=value
        )
