"""Diagnostics: which features and property types Alexa reports per device.

A property type the poll does not name arrives without a value, so its feature
yields no entity and nothing says why. The download lists every type the
account carries and Alexa's own schema for them, which is what adding one to
``queries.py`` needs: a guessed fragment fails the whole document.

Values are never written, only whether one arrived. Names of devices, their
ids and serial numbers, and everything in the config entry are left out.
"""

from __future__ import annotations

from collections.abc import Iterable
import re
from typing import Any

from homeassistant.core import HomeAssistant

from . import WorksWithAlexaConfigEntry
from .api import AmazonAlexaSession
from .features import raw_entities
from .models import Endpoint
from .protocol import WorksWithAlexaError
from .queries import ENDPOINTS_QUERY, schema_types_query

# The types the poll already reads.
_KNOWN_TYPES = frozenset(re.findall(r"\.\.\. on (\w+)", ENDPOINTS_QUERY))
_BATTERY = re.compile("battery", re.IGNORECASE)
_TYPE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

_MAX_ROUNDS = 6
_MAX_TYPES = 120
_TYPES_PER_REQUEST = 10


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: WorksWithAlexaConfigEntry
) -> dict[str, Any]:
    """Describe the account's features without identifying its devices."""
    coordinator = entry.runtime_data
    session = coordinator.session
    try:
        items = await session.async_get_endpoint_types()
    except WorksWithAlexaError as err:
        return {"error": _describe(err)}

    selected = set(coordinator.selected)
    devices = [
        _device(item, coordinator.data.get(item.get("id")), item.get("id") in selected)
        for item in items
        if isinstance(item, dict)
    ]
    features = [
        feature
        for item in items if isinstance(item, dict)
        for feature in item.get("features") or [] if isinstance(feature, dict)
    ]
    reported = {
        name
        for feature in features
        for name in [
            *(_typename(prop) for prop in feature.get("properties") or []),
            _typename(feature.get("configuration")),
        ]
        if name
    }
    containers = {
        name for part in ([i for i in items if isinstance(i, dict)], features)
        for value in part if (name := _typename(value))
    }
    return {
        "unread_types": sorted(reported - _KNOWN_TYPES),
        "devices": sorted(devices, key=lambda device: str(device["category"])),
        "schema": await _async_schema(session, containers, reported),
    }


def _describe(err: WorksWithAlexaError) -> str:
    return f"{type(err).__name__}: {str(err)[:500]}"


def _typename(value: Any) -> str | None:
    name = value.get("__typename") if isinstance(value, dict) else None
    return name if isinstance(name, str) and _TYPE_NAME.fullmatch(name) else None


def _device(item: dict[str, Any], endpoint: Endpoint | None, selected: bool) -> dict[str, Any]:
    """One device's features; ``endpoint`` is the last poll's view of it."""
    platforms: dict[str, list[str]] = {}
    for entity in raw_entities(endpoint) if endpoint else []:
        platforms.setdefault(entity.feature.key, []).append(entity.platform)
    features = []
    for raw in item.get("features") or []:
        if not isinstance(raw, dict):
            continue
        name, instance = raw.get("name"), raw.get("instance")
        key = f"{name}/{instance}" if instance else name
        polled = endpoint.features.get(key) if endpoint else None
        features.append({
            "name": name,
            "instance": instance,
            "label": polled.friendly_name if polled else None,
            "operations": [
                op.get("name") for op in raw.get("operations") or [] if isinstance(op, dict)
            ],
            "properties": [
                {"name": prop.get("name"), "type": _typename(prop)}
                for prop in raw.get("properties") or [] if isinstance(prop, dict)
            ],
            "configuration": _typename(raw.get("configuration")),
            "has_value": polled.value is not None if polled else None,
            "entities": platforms.get(key, []),
        })
    return {
        "category": endpoint.display_category if endpoint else None,
        "manufacturer": endpoint.manufacturer if endpoint else None,
        "model": endpoint.model if endpoint else None,
        "selected": selected,
        "features": features,
    }


async def _async_schema(
    session: AmazonAlexaSession, containers: set[str], reported: set[str]
) -> dict[str, Any]:
    """Alexa's definitions of the reported types, and of anything about batteries.

    Types the poll does not read, and battery ones, are followed into the types
    of their fields until only scalars are left; the others are described alone.
    """
    types: dict[str, Any] = {}
    errors: list[str] = []
    follow = {name for name in reported if name not in _KNOWN_TYPES or _BATTERY.search(name)}
    # The union or interface behind a feature's properties lists every property type.
    unions: set[str] = set()
    pending = containers | reported
    for _ in range(_MAX_ROUNDS):
        batch = sorted(pending - types.keys())[: _MAX_TYPES - len(types)]
        if not batch:
            break
        pending = set()
        for start in range(0, len(batch), _TYPES_PER_REQUEST):
            names = batch[start : start + _TYPES_PER_REQUEST]
            try:
                found = await session.async_get_schema_types(schema_types_query(names))
            except WorksWithAlexaError as err:
                # Schema reads are a bonus: keep the device list whatever happens.
                errors.append(_describe(err))
                return {"types": types, "errors": errors}
            for index, name in enumerate(names):
                types[name] = _type(found.get(f"t{index}"))
        for name in batch:
            described = types[name]
            if described is None:
                continue
            for field, target in described["fields"].items():
                base = target.strip("[]!")
                if name in containers and field == "properties":
                    unions.add(base)
                    pending.add(base)
                if name in follow or _BATTERY.search(field) or _BATTERY.search(base):
                    follow.add(base)
                    pending.add(base)
            members = described["possible_types"]
            if name in unions:
                members = [member for member in members if _BATTERY.search(member)]
            elif name not in follow:
                members = []
            follow.update(members)
            pending.update(members)
    return {"types": types, "errors": errors}


def _type(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    return {
        "kind": raw.get("kind"),
        "fields": {field["name"]: _spell(field.get("type")) for field in raw.get("fields") or []},
        "possible_types": _names(raw.get("possibleTypes")),
        "enum_values": _names(raw.get("enumValues")),
    }


def _names(raw: Iterable[dict[str, Any]] | None) -> list[str]:
    return [item["name"] for item in raw or []]


def _spell(raw: Any) -> str:
    """A type reference as GraphQL writes it, e.g. ``[Feature!]!``."""
    if not isinstance(raw, dict):
        return ""
    if raw.get("kind") == "NON_NULL":
        return f"{_spell(raw.get('ofType'))}!"
    if raw.get("kind") == "LIST":
        return f"[{_spell(raw.get('ofType'))}]"
    return str(raw.get("name") or "")
