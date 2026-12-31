"""GraphQL documents.

The exact document the Alexa app sends is not in ``ref/`` -- only the field
shapes are -- so this is reconstructed from ``ref/00`` §3, ``ref/04`` §1.2.2 and
``ref/06``. Two consequences:

* The ``properties`` union is spelled with explicit inline fragments covering
  every property type the target devices can return. If the server rejects an
  unknown fragment the query fails wholesale, so keep this list to types the
  spec actually attests.
* Field spellings were settled against the live schema (2026-09-13): one
  spelling per property type is requested and :mod:`.models` reads those, then
  ``_PROPERTY_FALLBACK`` (alone for feature types it has no entry for).
"""

from __future__ import annotations

from typing import Any

# Live-tested with Close Vanes. Automation IDs are distinct from endpoint IDs.
SCENES_QUERY = """
query Scenes($input: AutomationsInput!) {
  automations(input: $input) {
    items { __typename ... on ThirdPartyScene { id name type } }
    nextToken
  }
}
"""

ACTIVATE_SCENE_MUTATION = """
mutation ActivateScene($input: ActivateAutomationInput!) {
  activateAutomation(input: $input) {
    automation { __typename ... on ThirdPartyScene { name type lastActivatedAt } }
  }
}
"""

# One full query returns discovery *and* live state for every endpoint: ~550 ms
# for 73 endpoints, against ~22 s to poll them individually (ref/09). Asking for
# `configuration` alongside `properties` means capability and state arrive
# together, with no second round trip for bounds.
#
# `disablePagination` is the shape the sibling repo's tooling executes; without
# it the server silently returns one page (ref/06, canonical document).
#
# `name` under `properties` is what tells three `Setpoint` entries on one
# thermostat apart (target, lower, upper). The Lock, Reachability, InventoryLevel,
# ActionState and ActionConfiguration fragments were taken from a schema
# introspection on 2026-09-13, not guessed: an unknown fragment fails the whole
# document. ActionConfiguration carries a vacuum's actions (Clean / Vacuum /
# Mop, Dock / Empty), its request states (START / STOP / PAUSE / RESUME) and its
# room targets. The action and target fields are requested but not read since
# 2026-10-30; only the action status is used.
#
# The Brightness to SirenState fragments and the allowed-temperature-range
# fragment are spelled from the 2026-11-07 schema introspection; the whole
# document validated live on 2026-11-08 UTC. No device yet has sent the range
# or a power level. `Volume.value` is aliased: a second `value` field whose
# leaf is an Int, beside the temperature types' Float, is a GraphQL field
# conflict that would fail the whole document. `serialNumber { value { text } }`
# is the spelling alexa-remote2 8.0.5 sends on this same `endpoints.items`
# selection.
#
# `endpointReports { reporter { namespace } }` says who reports each endpoint to
# Alexa: SKILL (a vendor cloud through a linked skill), AAA (registered with
# Amazon directly) or ALEXABRIDGE. Spelled from the 2026-11-10 schema
# introspection and validated live the same day in the document as it then
# stood, with `friendlyName`. The reporter's `id` is never requested. It is a
# never-null list, so a null from Amazon on one endpoint nulls every endpoint
# of the reply; `api.async_get_endpoints` fails that poll rather than read it as
# an empty account.
#
# `friendlyNameObject { value { text } }` is the device name. `Endpoint.friendlyName`
# is deprecated ("Please use friendlyNameObject", schema introspection with
# deprecated fields, 2026-11-10); both gave the same name on every endpoint, live,
# the same day, in a separate read. This document, with `friendlyNameObject` and
# `endpointReports` together, was proven live on 2026-11-10.

# Amazon leaves a property out of the reply unless its type is named here. A battery
# is left out by `endpoints` even when named, and returned by `listEndpoints`: live
# on 2026-12-25, three Tapo cameras gave the levels the Alexa app showed, two of them
# unreachable at the time.

# A feature's values, one text for every read, so that a poll cannot ask for other
# values than the read its entities were made from.
_PROPERTIES = """\
        properties {
          __typename
          name
          ... on Power { powerStateValue }
          ... on ToggleState { toggleStateValue }
          ... on Mode { modeValue { value } }
          ... on RangeValue { rangeValue { value } }
          ... on TemperatureSensor { value { value scale } }
          ... on Setpoint { value { value scale } }
          ... on ThermostatMode { thermostatModeValue }
          ... on Lock { lockState }
          ... on Reachability { reachabilityStatusValue }
          ... on InventoryLevel { inventoryLevelValue { type value unit } }
          ... on ActionState { actionStateValue { status actionId targetIds } }
          ... on Brightness { brightnessStateValue }
          ... on Color { colorStateValue { hue saturation brightness } }
          ... on ColorTemperature { colorTemperatureInKelvinStateValue }
          ... on Percentage { percentageValue }
          ... on PowerLevel { powerLevelValue }
          ... on Volume { volumeValue: value { value } }
          ... on DetectionState { detectionStateValue }
          ... on Illuminance { illuminanceValue { value } }
          ... on ArmState { armStateValue }
          ... on SirenState { sirenStateValue { state } }
          ... on Battery { batteryValue { levelPercentage } }
          ... on ThermostatConfigurationAllowedTemperatureRange {
            thermostatAllowedTemperatureRangeValue {
              heating { minimum { value scale } maximum { value scale } }
              cooling { minimum { value scale } maximum { value scale } }
            }
          }
        }
"""

# An endpoint with everything the entities are made from.
_ENDPOINT_SELECTION = """
      id
      friendlyNameObject { value { text } }
      displayCategories { primary { value } }
      enablement
      endpointReports { reporter { namespace } }
      model { value { text } }
      manufacturer { value { text } }
      serialNumber { value { text } }
      features {
        name
        instance
        operations { name }
""" + _PROPERTIES + """        configuration {
          __typename
          ... on ModeConfiguration {
            order
            friendlyName { value { text } }
            modeOptions { value modeResources { friendlyName { value { text } } } }
          }
          ... on RangeConfiguration {
            friendlyName { value { text } }
            unitOfMeasure { value { text } }
            supportedRange { minimumValue maximumValue precision }
            presets { rangeValue }
          }
          ... on ToggleConfiguration { friendlyName { value { text } } }
          ... on ThermostatConfiguration { supportedModes }
          ... on InventoryConfiguration { measurement { level { type unit } } }
          ... on ActionConfiguration {
            action {
              supportedStates
              supportedActions { id friendlyNames { value { text } } }
            }
            target { supportedTargets { id friendlyNames { value { text } } } }
          }
        }
      }
"""

# The whole account: setup, the device picker, and the first read of an entry with
# no stored choice.
ENDPOINTS_QUERY = f"""
query Endpoints {{
  endpoints(endpointsQueryParams: {{paginationParams: {{disablePagination: true}}}}) {{
    items {{{_ENDPOINT_SELECTION}    }}
  }}
}}
"""

# Only the endpoints asked for, with the same selection: the first read after a
# start or reload.
# Proven live on 2026-12-23 with 85 ids in one read, endpoints of every reporter
# included. An id Amazon does not know is simply missing from the answer, and
# the order is not that of the whole-account document.
SELECTED_ENDPOINTS_QUERY = f"""
query SelectedEndpoints($ids: [String]) {{
  listEndpoints(listEndpointsInput: {{endpointIds: $ids, paginationParams: {{disablePagination: true}}}}) {{
    completeResult
    endpoints {{{_ENDPOINT_SELECTION}    }}
  }}
}}
"""

# The same endpoints with their current values and nothing else: every later poll.
# Less than half the answer (2026-12-25 UTC, 16 devices: 11 KB for 26 KB), with
# the same values. ``models.with_details`` adds what the first read said of them.
SELECTED_VALUES_QUERY = f"""
query SelectedValues($ids: [String]) {{
  listEndpoints(listEndpointsInput: {{endpointIds: $ids, paginationParams: {{disablePagination: true}}}}) {{
    completeResult
    endpoints {{
      id
      features {{
        name
        instance
{_PROPERTIES}      }}
    }}
  }}
}}
"""

# For diagnostics: what Alexa sends in place of a battery level it leaves out. Spelled
# from the 2026-12-31 schema introspection. The error's message is not asked for.
BATTERY_REPORT_QUERY = """
query BatteryReport($ids: [String]) {
  listEndpoints(listEndpointsInput: {endpointIds: $ids, paginationParams: {disablePagination: true}}) {
    endpoints {
      id
      features {
        name
        properties {
          __typename
          name
          type
          error { type }
          ... on Battery { timeOfSample batteryValue { levelPercentage } }
        }
      }
    }
  }
}
"""

# Battery refresh. The level goes missing from the polls after a while and is back once
# the device's page is opened in the Alexa app (seen 2026-12-31). What that page sends is
# not known, so `api.async_refresh_batteries` tries these in turn. The first is what
# alexapy and aioamazondevices send, the second what homebridge-alexa-smarthome does.
_BATTERY_SELECTION = """
      id
      legacyAppliance { applianceId entityId }
      features {
        name
        properties {
          __typename
          name
          ... on Battery { timeOfSample batteryValue { levelPercentage } }
        }
      }
"""
BATTERIES_QUERY = f"""
query Batteries($ids: [String]!) {{
  listEndpoints(
    listEndpointsInput: {{latencyTolerance: LOW, endpointIds: $ids, includeHouseholdDevices: true}}
  ) {{
    endpoints {{{_BATTERY_SELECTION}    }}
  }}
}}
"""
BATTERY_QUERY = f"""
query Battery($id: String!) {{
  endpoint(id: $id) {{{_BATTERY_SELECTION}  }}
}}
"""

# Writes. `instance` is the field all three reference implementations omit, and
# the reason none of them can drive a fan speed or a cover (ref/06, ref/07).
# `errors` is a sibling of the responses: HTTP 200 does not mean the command
# worked, and a batch can partially succeed (ref/00 §5).
#
# The requests are passed as a typed variable list and wrapped inline, which is
# the shape ref/07 confirmed by execution. Declaring a single
# `SetEndpointFeaturesInput` variable instead does not match what the caller
# sends, and the mismatch is invisible until the document itself validates.
#
# `responsePayload` is deliberately not selected: it is an object type, so
# requesting it bare fails validation outright, and nothing here consumes it --
# `check_control_result` reads only `endpointId` and `code`.
SET_ENDPOINT_FEATURES_MUTATION = """
mutation SetEndpointFeatures($r: [FeatureControlRequest!]!) {
  setEndpointFeatures(setEndpointFeaturesInput: {featureControlRequests: $r}) {
    featureControlResponses {
      endpointId
      featureName
      instance
      featureOperationName
      code
    }
    errors { endpointId code }
  }
}
"""


def feature_control_request(
    endpoint_id: str,
    feature_name: str,
    operation: str,
    *,
    instance: str | None = None,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one element of ``featureControlRequests``.

    ``payload`` keys on the bare property name -- ``{"mode": "2"}``, confirmed by
    execution. ``None`` omits the field: the lock rejects ``lock``/``unlock``
    with BAD_REQUEST when it carries ``"payload": {}`` and accepts them without
    it (confirmed on the Front Door, 2026-10-21). ``turnOn``/``turnOff`` pass
    ``{}`` explicitly, the shape confirmed for power. ``instance`` is omitted
    rather than sent as null for features that have none, such as ``power``.
    """
    request: dict[str, Any] = {
        "endpointId": endpoint_id,
        "featureName": feature_name,
        "featureOperationName": operation,
    }
    if payload is not None:
        request["payload"] = payload
    if instance is not None:
        request["instance"] = instance
    return request


def schema_types_query(names: list[str]) -> str:
    """Introspect several types at once, aliased ``t0``, ``t1``... in order.

    ``names`` go into the document as they are, so callers pass only GraphQL names.
    """
    types = "\n".join(
        f'  t{index}: __type(name: "{name}") {{ ...Described }}'
        for index, name in enumerate(names)
    )
    return f"""
query SchemaTypes {{
{types}
}}
fragment Described on __Type {{
  kind
  fields(includeDeprecated: true) {{
    name
    type {{ kind name ofType {{ kind name ofType {{ kind name ofType {{ kind name }} }} }} }}
  }}
  possibleTypes {{ name }}
  enumValues(includeDeprecated: true) {{ name }}
}}
"""
