"""The Works with Alexa integration.

Sets up one authenticated Amazon session per config entry and rebuilds it from
the stored refresh token on every start. Stored credentials are never deleted on
an error: an auth failure raises :class:`ConfigEntryAuthFailed` so Home Assistant
runs its reauth flow, and a transient failure raises
:class:`ConfigEntryNotReady` so it retries.
"""

from __future__ import annotations

from collections.abc import Iterable
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
)

from .auth_watch import auth_event, fingerprint
from .auth_runtime import AuthRuntime
from .const import (
    CONF_DIRECTED_ID,
    CONF_INCLUDE_ENDPOINTS,
    CONF_INCLUDE_SCENES,
    CONF_REFRESH_TOKEN,
    CONF_SCAN_INTERVAL,
    CONF_SCENE_NAMES,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    RETRY_INTERVAL,
)
from .coordinator import WorksWithAlexaCoordinator
from .dev_logging import async_enable_evidence_logging, event
from .features import READ_ONLY_PLATFORMS, writable_feature_keys
from .identity import account_id, is_email
from .protocol import AuthError, ThrottledError, WorksWithAlexaError
from .scenes import scene_unique_id, scenes_device_id

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.LOCK,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

type WorksWithAlexaConfigEntry = ConfigEntry[WorksWithAlexaCoordinator]


async def async_migrate_entry(
    hass: HomeAssistant, entry: WorksWithAlexaConfigEntry
) -> bool:
    """Bring an entry to 1.3, in one update.

    1.1 -> 1.2 replaces a stored account email with its one-way key; 1.2 -> 1.3
    moves the polling interval to the new default and stores the scenes' names.
    """
    if entry.version != 1:
        return False
    if entry.minor_version >= 3:
        return True
    changes: dict = {"minor_version": 3}
    if entry.minor_version < 2:
        changes.update(_without_email(entry))
    options = _options_for_1_3(hass, entry)
    if options != entry.options:
        changes["options"] = options
    hass.config_entries.async_update_entry(entry, **changes)
    event(_LOGGER, "entry.migrated", entry_id=entry.entry_id, minor_version=3,
          identity_replaced="data" in changes or "unique_id" in changes,
          options_changed="options" in changes)
    return True


def _without_email(entry: WorksWithAlexaConfigEntry) -> dict:
    """The changes that replace a stored account email with its one-way key.

    0.1.0 stored the account email as the unique id, as ``directed_id`` and in
    the generated title. The key keeps duplicate and same-account checks
    working; the email is no longer kept anywhere in the entry.
    """
    changes: dict = {}
    email = entry.data.get(CONF_DIRECTED_ID)
    if is_email(email):
        changes["data"] = {**entry.data, CONF_DIRECTED_ID: account_id(email)}
    if is_email(entry.unique_id):
        changes["unique_id"] = account_id(entry.unique_id)
    # Either stored email may have generated the title; an entry need not
    # carry directed_id at all.
    if entry.title in {
        f"Works with Alexa ({value})"
        for value in (email, entry.unique_id) if is_email(value)
    }:
        changes["title"] = "Works with Alexa"
    return changes


def _options_for_1_3(hass: HomeAssistant, entry: WorksWithAlexaConfigEntry) -> dict:
    """The entry's options for 1.3.

    Every older entry stores an interval, chosen or not. One under the new
    default is dropped, once; the user can choose a shorter one again. The
    scenes are no longer polled, so their names come from the buttons' registry
    entries: ``original_name`` is Alexa's name, whatever the user renamed.
    """
    options = dict(entry.options)
    if options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL) < DEFAULT_SCAN_INTERVAL:
        del options[CONF_SCAN_INTERVAL]
    if selected := options.get(CONF_INCLUDE_SCENES):
        entities = er.async_get(hass)
        names = options[CONF_SCENE_NAMES] = {}
        for automation_id in selected:
            entity_id = entities.async_get_entity_id(
                Platform.BUTTON, DOMAIN, scene_unique_id(entry.entry_id, automation_id)
            )
            row = entities.async_get(entity_id) if entity_id else None
            names[automation_id] = (row and row.original_name) or automation_id
    return options


async def async_setup_entry(
    hass: HomeAssistant, entry: WorksWithAlexaConfigEntry
) -> bool:
    """Rebuild the session from the stored refresh token."""
    await async_enable_evidence_logging(hass)
    event(_LOGGER, "entry.setup.started", entry_id=entry.entry_id)

    # Listens for Home Assistant's stop from here on, before the first await: a
    # stop during setup must retire the session.
    runtime = AuthRuntime(hass, entry)
    # The one cleanup hook, with no await since the client was made, so a failed
    # setup runs it too. Hooks pop last-first: this one runs last.
    entry.async_on_unload(runtime.cleanup)
    session = runtime.session
    auth_event("runtime.started", entry_id=entry.entry_id,
               rt_fingerprint=fingerprint(entry.data[CONF_REFRESH_TOKEN]),
               auth_method=entry.data.get("auth_method", "existing_credentials"),
               enrolled_at=entry.data.get("enrolled_at"))

    try:
        await session.async_setup()
    except AuthError as err:
        auth_event("reauth.required", level=logging.ERROR, entry_id=entry.entry_id,
                   stage=err.stage, root_token_rejected=err.root_token_rejected, trigger="setup")
        # Do not delete the stored credentials; let HA's reauth flow decide.
        raise ConfigEntryAuthFailed(str(err)) from err
    except WorksWithAlexaError as err:
        auth_event("setup.retry_required", level=logging.WARNING, entry_id=entry.entry_id,
                   error_type=type(err).__name__)
        not_ready = ConfigEntryNotReady(str(err))
        if isinstance(err, ThrottledError):
            # Set, not passed: 2026.3 takes no such argument, and ignores it.
            not_ready.retry_after = RETRY_INTERVAL
        raise not_ready from err

    coordinator = WorksWithAlexaCoordinator(hass, entry, session)
    # Fail setup here rather than after the platforms are up, so a bad first poll
    # surfaces as a retry instead of a shell of unavailable entities.
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    _purge_registry(hass, entry, coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    session.start_refresh_watcher(runtime.request_reauth)
    event(_LOGGER, "entry.setup.completed", entry_id=entry.entry_id,
          selected_devices=len(coordinator.selected), selected_scenes=len(coordinator.selected_scenes))
    return True


def _kept_identifiers(
    entry: WorksWithAlexaConfigEntry, endpoint_ids: Iterable[str]
) -> set[str]:
    """The device identifiers a selection keeps: the given endpoints, plus the
    Scenes device while at least one scene is selected."""
    keep = set(endpoint_ids)
    if entry.options.get(CONF_INCLUDE_SCENES, []):
        keep.add(scenes_device_id(entry.entry_id))
    return keep


def _our_identifiers(device: dr.DeviceEntry) -> set[str]:
    """The device's identifiers in this integration's domain."""
    return {identifier for domain, identifier in device.identifiers if domain == DOMAIN}


@callback
def _purge_registry(
    hass: HomeAssistant,
    entry: WorksWithAlexaConfigEntry,
    coordinator: WorksWithAlexaCoordinator,
) -> None:
    """Remove what the current selection no longer builds, once per setup.

    Home Assistant keeps a device or an entity in its registry once created, so
    simply not rebuilding it leaves an empty shell that can only be disabled.
    Three removals, in this order:

    1. Deselected devices. Only when the selection is an explicit list, and only
       devices not on it: an endpoint missing from a poll is a transient gap,
       not a decision to forget the device, so the selection decides what is
       kept rather than what the latest poll returned. Detached rather than
       deleted outright, so a device also provided by another integration
       survives.
    2. Unticked scene buttons, keeping the remaining ones; the Scenes device is
       detached once no scene is selected.
    3. Replaced sensors. An endpoint's operations can change between setups, so
       a sensor row whose feature a writable entity of a selected endpoint now
       provides is removed.
    """
    devices = dr.async_get(hass)
    entities = er.async_get(hass)

    include = entry.options.get(CONF_INCLUDE_ENDPOINTS)
    if include is not None:
        keep = _kept_identifiers(entry, include)
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            ours = _our_identifiers(device)
            if ours and not ours & keep:
                _LOGGER.debug("Removing deselected device %s", device.name)
                devices.async_update_device(
                    device.id, remove_config_entry_id=entry.entry_id
                )

    selected_scenes = set(entry.options.get(CONF_INCLUDE_SCENES, []))
    prefix = scene_unique_id(entry.entry_id, "")
    for entity in er.async_entries_for_config_entry(entities, entry.entry_id):
        if (
            entity.domain == "button"
            and entity.unique_id.startswith(prefix)
            and entity.unique_id[len(prefix):] not in selected_scenes
        ):
            entities.async_remove(entity.entity_id)
    if not selected_scenes:
        scenes_device = (DOMAIN, scenes_device_id(entry.entry_id))
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            if scenes_device in device.identifiers:
                devices.async_update_device(device.id, remove_config_entry_id=entry.entry_id)

    replaced = {
        f"{endpoint.endpoint_id}:{key}"
        for endpoint in coordinator.selected.values()
        for key in writable_feature_keys(endpoint)
    }
    for entity in er.async_entries_for_config_entry(entities, entry.entry_id):
        if entity.domain in READ_ONLY_PLATFORMS and entity.unique_id in replaced:
            event(_LOGGER, "entity.reclassified", old_platform=entity.domain)
            entities.async_remove(entity.entity_id)


async def async_remove_config_entry_device(
    hass: HomeAssistant,
    entry: WorksWithAlexaConfigEntry,
    device: dr.DeviceEntry,
) -> bool:
    """Allow deleting a device from the UI once it is no longer selected.

    Without this hook Home Assistant offers only "disable". A device that is
    still selected must not be deletable, or it would reappear on the next poll.
    """
    coordinator = getattr(entry, "runtime_data", None)
    if coordinator is None:
        return True
    return not (_our_identifiers(device) & _kept_identifiers(entry, coordinator.selected))


async def async_unload_entry(
    hass: HomeAssistant, entry: WorksWithAlexaConfigEntry
) -> bool:
    """Unload the entry and its platforms."""
    event(_LOGGER, "entry.unload", entry_id=entry.entry_id)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
