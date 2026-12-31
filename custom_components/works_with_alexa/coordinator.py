"""Polling coordinator for Works with Alexa.

One query per interval returns every chosen endpoint with its state, so a single
coordinator backs every entity rather than each entity polling for itself.
Amazon's traffic is kept low on purpose: only the chosen endpoints are asked
for, nothing is asked for when none is chosen, and a refusal makes the next
reads wait longer. The first read brings everything about them, every later one
their values alone. Scenes are never polled; the config and options flows list
them when the user opens the scene page.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import AmazonAlexaSession
from .auth_watch import auth_event
from .const import (
    BATTERY_INTERVAL,
    COMMAND_READ_DELAY,
    CONF_INCLUDE_ENDPOINTS,
    CONF_INCLUDE_SCENES,
    CONF_SCAN_INTERVAL,
    CONF_SCENE_NAMES,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
    RETRY_INTERVAL,
    THROTTLED_INTERVAL,
)
from .models import FEATURE_ENDPOINT_HEALTH, Endpoint, with_details
from .dev_logging import event
from .scenes import AlexaScene
from .protocol import AuthError, ThrottledError, WorksWithAlexaError

_LOGGER = logging.getLogger(__name__)


def scan_interval(entry: ConfigEntry) -> int:
    """The entry's polling interval in seconds, never under the minimum.

    A stored value can be: v0.5.0 allowed 15 s, and an entry taken back to it
    and forward again is not migrated a second time.
    """
    return max(MIN_SCAN_INTERVAL, entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))


class WorksWithAlexaCoordinator(DataUpdateCoordinator[dict[str, Endpoint]]):
    """Keeps one account's chosen endpoints fresh for every platform."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        session: AmazonAlexaSession,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=scan_interval(entry)),
            # Counts from the first command: Alexa needs a moment to hear back
            # from the device, and a burst of commands shares one read.
            request_refresh_debouncer=Debouncer(
                hass, _LOGGER, cooldown=COMMAND_READ_DELAY, immediate=False
            ),
        )
        self.session = session
        # The first good read, whole: the names, operations and configurations
        # that later ones do not ask for. Only a reload reads them again, as it
        # does for the entities made from them. Not ``data``, which loses an
        # endpoint while it is missing from a read.
        self._known: dict[str, Endpoint] = {}
        self._batteries_due = 0.0
        # What each way of asking for battery levels last gave, for diagnostics.
        self.battery_refresh: list[dict[str, Any]] = []

    @property
    def selected_scenes(self) -> dict[str, AlexaScene]:
        """The chosen scenes, from the options alone: always an explicit opt-in.

        A scene stored without its name goes by its id.
        """
        options = self.config_entry.options
        names = options.get(CONF_SCENE_NAMES, {})
        return {
            automation_id: AlexaScene(automation_id, names.get(automation_id) or automation_id)
            for automation_id in options.get(CONF_INCLUDE_SCENES, [])
        }

    @property
    def selected(self) -> dict[str, Endpoint]:
        """The endpoints the user chose to expose raw, one entity per feature.

        A missing option means the selection was never made and everything is
        included; an empty list means the user chose nothing.
        """
        include = self.config_entry.options.get(CONF_INCLUDE_ENDPOINTS)
        if include is None:
            return self.data
        allowed = set(include)
        return {
            endpoint_id: endpoint
            for endpoint_id, endpoint in self.data.items()
            if endpoint_id in allowed
        }

    async def _async_update_data(self) -> dict[str, Endpoint]:
        """Fetch the chosen endpoints, keyed by endpoint id."""
        include = self.config_entry.options.get(CONF_INCLUDE_ENDPOINTS)
        if include == []:
            return {}
        known = self._known
        ids = list(known) if known else include
        event(_LOGGER, "poll.started")
        try:
            endpoints = await self.session.async_get_endpoints(ids, poll=True, values_only=bool(known))
        except AuthError as err:
            auth_event("reauth.required", level=logging.ERROR, entry_id=self.config_entry.entry_id,
                       stage=err.stage, root_token_rejected=err.root_token_rejected, trigger="poll")
            event(_LOGGER, "poll.failed", level=logging.ERROR, error_type=type(err).__name__)
            # Never discard the stored credentials -- hand off to HA's reauth
            # flow and let it decide (ref/10).
            raise ConfigEntryAuthFailed(str(err)) from err
        except WorksWithAlexaError as err:
            wait = self._wait_after(err)
            event(_LOGGER, "poll.failed", level=logging.ERROR, error_type=type(err).__name__,
                  retry_after=wait)
            raise UpdateFailed(str(err), retry_after=wait) from err
        if known:
            endpoints = {
                endpoint_id: with_details(endpoint, known[endpoint_id])
                for endpoint_id, endpoint in endpoints.items()
                if endpoint_id in known
            }
            await self._async_refresh_batteries(endpoints)
        else:
            self._known = endpoints
        event(_LOGGER, "poll.completed", endpoints=len(endpoints),
              asked=None if ids is None else len(ids), values_only=bool(known))
        return endpoints

    async def _async_refresh_batteries(self, endpoints: dict[str, Endpoint]) -> None:
        """Have Alexa refresh battery levels every ``BATTERY_INTERVAL``, into this poll.

        Alexa stops sending a level after a while unless something asks for it, as the
        device's page in the Alexa app does. Only for devices with a battery sensor in
        use: ``endpointHealth`` alone does not tell, since plugs and lights have it too.
        """
        if time.monotonic() < self._batteries_due:
            return
        registry = er.async_get(self.hass)
        ids = []
        for endpoint_id in endpoints:
            entity_id = registry.async_get_entity_id(
                "sensor", DOMAIN, f"{endpoint_id}:{FEATURE_ENDPOINT_HEALTH}"
            )
            if entity_id and (row := registry.async_get(entity_id)) and not row.disabled:
                ids.append(endpoint_id)
        if not ids:
            return
        self._batteries_due = time.monotonic() + BATTERY_INTERVAL
        levels, self.battery_refresh = await self.session.async_refresh_batteries(ids)
        for endpoint_id, properties in levels.items():
            endpoint = endpoints.get(endpoint_id)
            health = endpoint.feature(FEATURE_ENDPOINT_HEALTH) if endpoint else None
            if health is not None:
                endpoints[endpoint_id] = replace(endpoint, features={
                    **endpoint.features, health.key: replace(health, properties=properties),
                })

    @callback
    def _async_refresh_finished(self) -> None:
        """Drop a read asked for while this one, now failed, was still under way.

        A command answered in that moment still saw the last good read. Its own
        read would follow within seconds and, during a refusal, turn a minute's
        wait into five.
        """
        if not self.last_update_success:
            self._debounced_refresh.async_cancel()

    def _wait_after(self, err: WorksWithAlexaError) -> float | None:
        """Seconds until the read after a failed one; ``None`` keeps the usual wait.

        Every entity is unavailable until a read works again, and most failures
        are gone a minute later. A second refusal in a row is not one of those.
        """
        refused = isinstance(err, ThrottledError)
        if self.data is None:
            # The first read, during setup: only a refusal slows down Home
            # Assistant's own retry.
            return RETRY_INTERVAL if refused else None
        # Home Assistant keeps ``last_exception`` after a good read, so it counts
        # only while the last read is the one that failed.
        if refused and not self.last_update_success and isinstance(
            getattr(self.last_exception, "__cause__", None), ThrottledError
        ):
            return max(self.update_interval.total_seconds(), THROTTLED_INTERVAL)
        if refused or self.last_update_success:
            return RETRY_INTERVAL
        return None
