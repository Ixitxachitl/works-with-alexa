"""Diagnostics only: look for a camera's battery level everywhere Alexa may keep it.

The bulk poll returns ``endpointHealth`` without a battery for cameras whose level
the Alexa app shows. Each source below is read once per diagnostics download, on
its own, so one that fails says so and the rest still answer. Nothing here runs
during polling, and nothing is sent to a device by this integration.

Only battery and endpoint-health values are written. Every id is replaced.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
import json
import re
from typing import Any

from .api import AmazonAlexaSession
from .models import Endpoint

_MAX_CAMERAS = 8
_BATTERY = re.compile("batter", re.IGNORECASE)
_HEALTH = re.compile("batter|endpointhealth", re.IGNORECASE)
_RELATED = re.compile("batter|endpoint|appliance|device|feature|state", re.IGNORECASE)
_IDS = re.compile(
    r"amzn1\.[\w.\-]+|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
    re.IGNORECASE,
)

_LEGACY_QUERY = """
query LegacyAppliances {
  endpoints(endpointsQueryParams: {paginationParams: {disablePagination: true}}) {
    items { id legacyAppliance { applianceId entityId capabilities } }
  }
}
"""

# `getEndpointFeatures` as alexapy and aioamazondevices send it, which names the
# endpoints to read; `%s` is the latency argument, or nothing.
_FEATURES_QUERY = """
query getEndpointFeatures($endpointIds: [String]!) {
  listEndpoints(
    listEndpointsInput: {%s endpointIds: $endpointIds, includeHouseholdDevices: true}
  ) {
    endpoints {
      id
      features {
        name
        instance
        properties {
          __typename
          name
          type
          accuracy
          error { type message }
          ... on Battery {
            batteryValue {
              levelPercentage
              health { state reasons }
              chargingHealth { state reason }
            }
            timeOfSample
          }
        }
      }
    }
  }
}
"""

_SCHEMA_NAMES_QUERY = """
query SchemaNames {
  __schema {
    queryType {
      fields(includeDeprecated: true) {
        name
        args { name type { kind name ofType { kind name ofType { kind name } } } }
      }
    }
    types {
      name
      fields(includeDeprecated: true) { name }
      inputFields { name }
    }
  }
}
"""

_LATENCY_QUERY = """
query Latency {
  __type(name: "ListEndpointsInput") {
    inputFields { name type { name enumValues { name } ofType { name enumValues { name } } } }
  }
}
"""


async def async_probe_battery(
    session: AmazonAlexaSession, endpoints: Iterable[Endpoint]
) -> dict[str, Any]:
    """What each source says about the batteries of the selected cameras."""
    cameras = [e for e in endpoints if e.display_category == "CAMERA"][:_MAX_CAMERAS]
    ids = {camera.endpoint_id: f"camera {n}" for n, camera in enumerate(cameras, 1)}
    out: dict[str, Any] = {
        "cameras": {ids[c.endpoint_id]: c.model for c in cameras},
    }

    async def attempt(name: str, read: Callable[[], Awaitable[Any]]) -> Any:
        # Unknown shapes are the point of a probe, so nothing may escape it.
        try:
            out[name] = await read()
        except Exception as err:  # noqa: BLE001
            out[name] = {"error": f"{type(err).__name__}: {str(err)[:500]}"}
            return None
        return out[name]

    await attempt("schema_names", lambda: _schema_names(session))
    if not cameras:
        return _scrub(out, {})

    # Legacy ids address the older API; they join `ids` so they are replaced too.
    entity_ids: list[str] = []
    appliance_ids: list[str] = []

    async def legacy() -> Any:
        data = await session.async_read(_LEGACY_QUERY)
        found = {}
        for item in (data.get("endpoints") or {}).get("items") or []:
            label = ids.get((item or {}).get("id"))
            appliance = (item or {}).get("legacyAppliance")
            if label is None or not isinstance(appliance, dict):
                continue
            for key, bucket in (("entityId", entity_ids), ("applianceId", appliance_ids)):
                if isinstance(value := appliance.get(key), str) and value:
                    bucket.append(value)
                    ids[value] = label
            found[label] = [_capability(raw) for raw in _loads(appliance.get("capabilities")) or []]
        return found

    await attempt("declared_capabilities", legacy)
    for kind, wanted in (("ENTITY", entity_ids), ("APPLIANCE", appliance_ids)):
        if wanted:
            await attempt(
                f"phoenix_{kind.lower()}",
                lambda kind=kind, wanted=wanted: _phoenix(session, kind, wanted, ids),
            )

    endpoint_ids = [camera.endpoint_id for camera in cameras]
    levels = await attempt("latency_values", lambda: _latency_values(session)) or ["LOW"]
    for level in [None, *levels]:
        await attempt(
            f"list_endpoints_{level or 'default'}",
            lambda level=level: _features(session, level, endpoint_ids, ids),
        )
    return _scrub(out, ids)


async def _schema_names(session: AmazonAlexaSession) -> dict[str, Any]:
    schema = (await session.async_read(_SCHEMA_NAMES_QUERY)).get("__schema") or {}
    battery = {}
    for kind in schema.get("types") or []:
        name = kind["name"]
        fields = [f["name"] for key in ("fields", "inputFields") for f in kind.get(key) or []]
        if _BATTERY.search(name):
            battery[name] = fields
        elif hits := [field for field in fields if _BATTERY.search(field)]:
            battery[name] = hits
    queries = {
        field["name"]: {arg["name"]: _type_name(arg["type"]) for arg in field.get("args") or []}
        for field in (schema.get("queryType") or {}).get("fields") or []
        if _RELATED.search(field["name"])
    }
    return {"battery": battery, "queries": queries}


def _type_name(raw: Any) -> str | None:
    while isinstance(raw, dict):
        if raw.get("name"):
            return raw["name"]
        raw = raw.get("ofType")
    return None


async def _latency_values(session: AmazonAlexaSession) -> list[str]:
    described = (await session.async_read(_LATENCY_QUERY)).get("__type") or {}
    for field in described.get("inputFields") or []:
        if field["name"] == "latencyTolerance":
            kind = field.get("type") or {}
            values = kind.get("enumValues") or (kind.get("ofType") or {}).get("enumValues") or []
            return [v["name"] for v in values if re.fullmatch(r"[A-Z_]+", v["name"])][:4]
    return []


async def _features(
    session: AmazonAlexaSession, level: str | None, endpoint_ids: list[str], ids: dict[str, str]
) -> dict[str, Any]:
    query = _FEATURES_QUERY % (f"latencyTolerance: {level}," if level else "")
    data = await session.async_read(query, {"endpointIds": endpoint_ids})
    return {
        ids.get(endpoint.get("id"), "other"): [
            {
                "name": feature.get("name"),
                "instance": feature.get("instance"),
                "properties": feature.get("properties"),
            }
            for feature in endpoint.get("features") or []
            if feature and (feature.get("properties") or _HEALTH.search(str(feature.get("name"))))
        ]
        for endpoint in (data.get("listEndpoints") or {}).get("endpoints") or [] if endpoint
    }


async def _phoenix(
    session: AmazonAlexaSession, kind: str, wanted: list[str], ids: dict[str, str]
) -> dict[str, Any]:
    data = await session.async_get_phoenix_state(wanted, kind)
    states: dict[str, Any] = {}
    for device in data.get("deviceStates") or []:
        label = ids.get((device.get("entity") or {}).get("entityId"), "other")
        for raw in device.get("capabilityStates") or []:
            state = _loads(raw)
            if not isinstance(state, dict):
                continue
            row = {key: state.get(key) for key in ("namespace", "name", "instance")}
            if _HEALTH.search(f"{row['namespace']} {row['name']}") or _BATTERY.search(str(raw)):
                row["value"] = state.get("value")
            states.setdefault(label, []).append(row)
    errors = [
        {"camera": ids.get((e.get("entity") or {}).get("entityId"), "other"), "code": e.get("code")}
        for e in data.get("errors") or [] if isinstance(e, dict)
    ]
    return {"states": states, "errors": errors}


def _capability(raw: Any) -> dict[str, Any]:
    """The interface and property names of one declared capability."""
    raw = _loads(raw)
    if not isinstance(raw, dict):
        return {"unreadable": type(raw).__name__}
    properties = raw.get("properties")
    properties = properties if isinstance(properties, dict) else {}
    return {
        "interface": raw.get("interfaceName") or raw.get("interface"),
        "version": raw.get("version"),
        "instance": raw.get("instance"),
        "properties": [
            item.get("name") for item in properties.get("supported") or [] if isinstance(item, dict)
        ],
        "retrievable": properties.get("retrievable"),
        "proactively_reported": properties.get("proactivelyReported"),
    }


def _loads(raw: Any) -> Any:
    """Decode a value Amazon may send as JSON text."""
    if not isinstance(raw, str):
        return raw
    try:
        return json.loads(raw)
    except ValueError:
        return None


def _scrub(value: Any, ids: dict[str, str]) -> Any:
    """Replace every id, wherever it appears in a string."""
    if isinstance(value, dict):
        return {_scrub(key, ids): _scrub(item, ids) for key, item in value.items()}
    if isinstance(value, list):
        return [_scrub(item, ids) for item in value]
    if isinstance(value, str):
        for known in sorted(ids, key=len, reverse=True):
            value = value.replace(known, "<id>")
        return _IDS.sub("<id>", value)
    return value
