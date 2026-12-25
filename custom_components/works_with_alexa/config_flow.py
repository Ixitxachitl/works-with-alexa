"""Setup, the gear and "sign in again" for Works with Alexa.

Setup and the gear open the same page of devices and scenes, and all three share the
two Amazon sign-in pages: :class:`_SharedPages` holds both. The pictures and the HTML
are in ``setup_pages.py``.
"""

from __future__ import annotations

from abc import abstractmethod
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
import logging
from typing import TYPE_CHECKING, Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    ConfigEntry,
    ConfigEntryBaseFlow,
    ConfigFlow,
    ConfigEntryState,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .auth_runtime import new_session
from .auth_watch import auth_event, fingerprint
from .enrollment import DirectEnrollment, InvalidRedirect
from .dev_logging import async_enable_evidence_logging, event
from .identity import account_id, is_email
from .const import (
    COMMAND_READ_DELAY, CONF_DEVICE_SERIAL, CONF_DIRECTED_ID, CONF_INCLUDE_ENDPOINTS,
    CONF_INCLUDE_SCENES, CONF_MAC_DMS, CONF_REFRESH_TOKEN, CONF_SCAN_INTERVAL, CONF_SCENE_NAMES,
    CONF_URL, DEFAULT_DOMAIN, DEFAULT_SCAN_INTERVAL, DOMAIN, MARKETPLACES, MIN_SCAN_INTERVAL,
)
from .coordinator import scan_interval
from .features import endpoint_choices
from .scenes import AlexaScene, scene_choices
from .setup_pages import async_pictures, has_first_page
from .protocol import AuthError, WorksWithAlexaError

if TYPE_CHECKING:
    from .api import AmazonAlexaSession

_LOGGER = logging.getLogger(__name__)


def _unmigrated_for(unique_id: str | None, account: str) -> bool:
    """Whether an entry not loaded since 0.1.0 still holds this account's email as its unique id."""
    return is_email(unique_id) and account_id(unique_id) == account


def _chosen(ids: list[str] | None, missing: str) -> str:
    """A row's count. In code, because the texts file may not hold a plural form."""
    if ids is None:
        return missing
    return f"{len(ids)} chosen" if ids else "None chosen"


def _scene_options(ticked: list[str], offered: dict[str, AlexaScene]) -> dict[str, Any]:
    """The options for the ticked scenes: their ids, and the names their buttons take."""
    return {
        CONF_INCLUDE_SCENES: ticked,
        CONF_SCENE_NAMES: {automation_id: offered[automation_id].name for automation_id in ticked},
    }


class _SharedPages(ConfigEntryBaseFlow):
    """The pages setup, the gear and Home Assistant's "sign in again" prompt have in common."""

    _url: str = DEFAULT_DOMAIN
    _direct_enrollment: DirectEnrollment | None = None
    _direct_credentials: dict[str, Any] | None = None
    # What the scene page shows, so its submission can store the names. None
    # until a list was asked for: there is nothing to submit yet.
    _offered_scenes: dict[str, AlexaScene] | None = None

    # --- what each flow answers for itself ----------------------------------

    @abstractmethod
    def _signin_entry(self) -> ConfigEntry | None:
        """The entry being signed in again; ``None`` at setup."""

    async def _async_account_verified(self, session: AmazonAlexaSession) -> None:
        """Use the sign-in's session for more, before it is released."""

    @abstractmethod
    async def _async_finalize(
        self, credentials: dict[str, Any], account: str
    ) -> ConfigFlowResult:
        """What follows a sign-in whose account Amazon confirmed."""

    @abstractmethod
    async def _async_read_devices(self) -> dict[str, Any]:
        """Every endpoint on the account."""

    @abstractmethod
    async def _async_read_scenes(self) -> dict[str, AlexaScene]:
        """Every scene on the account."""

    def _refused(self, err: WorksWithAlexaError) -> ConfigFlowResult | None:
        """What to do instead of showing a failed list, if anything."""
        return None

    # --- signing in ---------------------------------------------------------

    def _start_sign_in(self, url: str) -> None:
        """Begin one enrollment, on the entry's own device identity if there is an entry."""
        self._url = url
        self._direct_credentials = None
        self._direct_enrollment = DirectEnrollment(url)
        if (entry := self._signin_entry()) is not None:
            self._direct_enrollment.device_serial = entry.data[CONF_DEVICE_SERIAL]

    def _signin_title(self, step: str) -> str:
        """Setup numbers its pages. The others share two of them, and are not setup."""
        return step if self._signin_entry() is None else "Sign in to Amazon"

    async def async_step_login_direct(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the marketplace before opening Amazon directly in a browser."""
        if user_input is not None:
            self._start_sign_in(user_input[CONF_URL])
            auth_event("signin.started", method="direct_browser", interactive=True)
            return await self.async_step_direct_redirect()
        servers = SelectSelector(SelectSelectorConfig(
            options=list(MARKETPLACES), mode=SelectSelectorMode.DROPDOWN,
        ))
        return self.async_show_form(
            step_id="login_direct",
            data_schema=vol.Schema({vol.Required(CONF_URL, default=self._url): servers}),
            description_placeholders={
                "title": self._signin_title("Step 1 of 3"),
                **(await async_pictures(self.hass)).server_page(),
            },
        )

    async def async_step_direct_redirect(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Register once, then verify and use the signed-in account."""
        enrollment = self._direct_enrollment
        if enrollment is None:
            return await self.async_step_login_direct()
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input.get("restart_login"):
                self._direct_enrollment = None
                self._direct_credentials = None
                return await self.async_step_login_direct()
            try:
                if self._direct_credentials is None:
                    code = enrollment.authorization_code(user_input.get("redirect_url", ""))
                    # An isolated client avoids sending another account's cookies.
                    async with aiohttp.ClientSession(
                        cookie_jar=aiohttp.DummyCookieJar(),
                        timeout=aiohttp.ClientTimeout(total=60),
                        headers={"User-Agent": (
                            "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) "
                            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148"
                        )},
                    ) as session:
                        self._direct_credentials = await enrollment.async_register(session, code)
                return await self._async_complete_browser_signin(self._direct_credentials)
            except InvalidRedirect:
                errors["redirect_url"] = "invalid_redirect"
            except AuthError:
                # Refused for good: kept, they would be tried again in place of
                # the address of a new sign-in.
                self._direct_credentials = None
                auth_event("signin.failed", level=logging.ERROR, stage="enrollment_or_verification")
                errors["base"] = "direct_login_failed"
            except (WorksWithAlexaError, aiohttp.ClientError, TimeoutError):
                auth_event("signin.retry_required", level=logging.WARNING)
                errors["base"] = "cannot_connect"
        return self.async_show_form(
            step_id="direct_redirect",
            data_schema=vol.Schema({
                vol.Optional("redirect_url"): TextSelector(TextSelectorConfig(
                    type=TextSelectorType.TEXT, multiline=True,
                )),
                vol.Optional("restart_login", default=False): bool,
            }),
            description_placeholders={
                "title": self._signin_title("Step 2 of 3"),
                "login_url": enrollment.login_url,
                # Drawn each time: Home Assistant opens its prompt without a browser.
                **(await async_pictures(self.hass)).sign_in_page(),
            },
            errors=errors,
        )

    async def _async_complete_browser_signin(
        self, credentials: dict[str, Any]
    ) -> ConfigFlowResult:
        """Verify the account before creating or replacing an entry."""
        # Leaving the block releases the session and copies any rotation back
        # into the credentials.
        async with self._signed_in(credentials) as session:
            email = await session.async_get_account_email()
            if not email:
                raise AuthError("Amazon did not identify the signed-in account")
            await self._async_account_verified(session)
        auth_event("signin.verified", method="direct_browser",
                   rt_fingerprint=fingerprint(credentials["refresh_token"]))
        # The account is known by a one-way key of the email; the email itself
        # is never stored.
        return await self._async_finalize(credentials, account_id(email))

    @asynccontextmanager
    async def _signed_in(
        self, credentials: dict[str, Any]
    ) -> AsyncIterator[AmazonAlexaSession]:
        """A live session built from the credentials, released on leaving.

        Raises :class:`AuthError` if the credentials are not accepted, or
        :class:`WorksWithAlexaError` if Amazon could not be reached. On every
        path the session is released first, then any rotation is copied back
        into ``credentials`` -- a reply that landed during a cancelled setup or
        a cancelled release is kept.
        """
        session = new_session(
            self.hass,
            domain=self._url,
            refresh_token=credentials["refresh_token"],
            mac_dms=credentials["mac_dms"],
        )
        try:
            await session.async_setup()
            yield session
        finally:
            try:
                # Settles and detaches; never raises, so the original error survives.
                await session.async_release()
            finally:
                credentials.update(refresh_token=session.refresh_token, mac_dms=session.mac_dms)

    def _entry_data(self, credentials: dict[str, Any], account: str) -> dict[str, Any]:
        """The entry's record: the marketplace, the account key and the credentials."""
        return {
            CONF_URL: self._url,
            CONF_DIRECTED_ID: account,
            CONF_DEVICE_SERIAL: credentials["device_serial"],
            CONF_REFRESH_TOKEN: credentials["refresh_token"],
            CONF_MAC_DMS: credentials["mac_dms"],
            "auth_method": "direct_browser",
            "enrolled_at": credentials["enrolled_at"],
        }

    def _signin_completed(self, credentials: dict[str, Any]) -> None:
        """The one ``signin.completed`` event: a new sign-in names its entry, a new entry does not."""
        entry = self._signin_entry()
        fields = {} if entry is None else {"entry_id": entry.entry_id}
        auth_event("signin.completed", **fields, method="direct_browser",
                   reauth=entry is not None,
                   rt_fingerprint=fingerprint(credentials["refresh_token"]))

    # --- devices and scenes -------------------------------------------------

    def _show_choices(
        self, step_id: str, stored: Mapping[str, Any], own_rows: list[str], *,
        no_device_choice: str, **placeholders: str,
    ) -> ConfigFlowResult:
        """The page setup and the gear share: what is chosen, and the flow's own last rows.

        It asks Amazon for nothing. ``no_device_choice`` is what a missing device
        choice means to this flow.
        """
        return self.async_show_menu(
            step_id=step_id,
            menu_options=["devices", "scenes", *own_rows],
            description_placeholders={
                "devices": _chosen(stored.get(CONF_INCLUDE_ENDPOINTS), no_device_choice),
                "scenes": _chosen(stored.get(CONF_INCLUDE_SCENES), "None chosen"),
                **placeholders,
            },
        )

    async def _async_device_list(self, stored: list[str] | None) -> ConfigFlowResult:
        """The device checkboxes, the stored ones ticked; ``None`` ticks every one."""
        try:
            choices = endpoint_choices(await self._async_read_devices())
        except WorksWithAlexaError as err:
            if (instead := self._refused(err)) is not None:
                return instead
            _LOGGER.warning("Could not list devices to choose from: %s", err)
            return self._nothing_listed("devices", "devices_unavailable")
        if not choices:
            return self._nothing_listed("devices", "no_devices")
        # A stored choice can name endpoints that are not offered: one saved
        # before the list was narrowed to real devices, or a device since removed
        # from the account. They cannot be ticked, so they are dropped.
        ticked = [key for key in choices if stored is None or key in stored]
        return self._checkbox_form("devices", CONF_INCLUDE_ENDPOINTS, choices, ticked)

    async def _async_scene_list(self, stored: dict[str, AlexaScene]) -> ConfigFlowResult:
        """The scene checkboxes, the stored ones ticked. Opening this page is what asks for them."""
        errors: dict[str, str] = {}
        try:
            offered = await self._async_read_scenes()
        except WorksWithAlexaError as err:
            if (instead := self._refused(err)) is not None:
                return instead
            _LOGGER.warning("Could not list Alexa scenes to choose from: %s", err)
            errors["base"] = "scenes_unavailable"
            offered = {}
        # Without a list from Amazon the stored scenes stay, still ticked.
        self._offered_scenes = offered or stored
        if not self._offered_scenes:
            return self._nothing_listed("scenes", errors.get("base", "no_scenes"))
        choices = scene_choices(self._offered_scenes)
        ticked = [key for key in choices if key in stored]
        return self._checkbox_form("scenes", CONF_INCLUDE_SCENES, choices, ticked, errors)

    def _checkbox_form(
        self, step_id: str, key: str, choices: dict[str, str], ticked: list[str],
        errors: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        """One checkbox list, every choice visible: optional, so submitting nothing is allowed.

        Its submission always carries ``key``: Home Assistant fills in the default.
        """
        selector = SelectSelector(SelectSelectorConfig(
            options=[{"value": value, "label": label} for value, label in choices.items()],
            multiple=True,
            mode=SelectSelectorMode.LIST,
        ))
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema({vol.Optional(key, default=ticked): selector}),
            errors=errors,
        )

    def _nothing_listed(self, step_id: str, error: str) -> ConfigFlowResult:
        """The page without its list, saying why. Its submission carries no choice (``{}``)."""
        return self.async_show_form(
            step_id=step_id, data_schema=vol.Schema({}), errors={"base": error},
        )


class WorksWithAlexaConfigFlow(_SharedPages, ConfigFlow, domain=DOMAIN):
    """Setup, and Home Assistant's own "sign in again" prompt."""

    VERSION = 1
    # 1.2: the account identity is stored as a one-way key, never the email.
    # 1.3: the selected scenes' names are stored; intervals under the new default dropped.
    MINOR_VERSION = 3

    def __init__(self) -> None:
        # The entry's options so far. Kept until Finish: nothing is stored before.
        self._choices: dict[str, Any] = {}
        # Read with the sign-in's own session; None if that failed.
        self._endpoints: dict[str, Any] | None = None

    def _signin_entry(self) -> ConfigEntry | None:
        return self._get_reauth_entry() if self.source == SOURCE_REAUTH else None

    # --- setup --------------------------------------------------------------

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Say what the integration does, where Home Assistant can draw that page."""
        if user_input is None:
            await async_enable_evidence_logging(self.hass)
            event(_LOGGER, "config.started")
            if has_first_page():
                return self.async_show_form(
                    step_id="user",
                    data_schema=vol.Schema({}),
                    description_placeholders=(await async_pictures(self.hass)).first_page(),
                )
        return await self.async_step_login_direct()

    async def _async_account_verified(self, session: AmazonAlexaSession) -> None:
        """At setup, one session checks the account and lists its devices."""
        if self.source != SOURCE_REAUTH:
            await self._async_list(session)

    async def _async_list(self, session: AmazonAlexaSession) -> None:
        """Read the devices for the list. A failure is not worth the sign-in: the page tries again."""
        try:
            self._endpoints = await session.async_get_endpoints()
        except WorksWithAlexaError as err:
            _LOGGER.warning("Could not list devices to choose from: %s", err)
            self._endpoints = None

    async def _async_finalize(
        self, credentials: dict[str, Any], account: str
    ) -> ConfigFlowResult:
        """Claim the account, then let the user pick what to bring in."""
        # The account identity is the unique id, so re-registering the same
        # account is recognised as a duplicate. Checked before the shared page
        # so a duplicate aborts immediately rather than after the user has
        # worked through a long list.
        if self.source == SOURCE_REAUTH:
            # Re-authenticating replaces the credentials on the existing entry.
            # Treating it as a new entry would abort as already-configured, which
            # is what made reauth impossible to complete.
            entry = self._get_reauth_entry()
            # Not loaded since 0.1.0, so not yet migrated: the email is still its
            # unique id. Migration replaces it on the next load.
            unique_id = entry.unique_id if _unmigrated_for(entry.unique_id, account) else account
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_mismatch(reason="wrong_account")
            self._signin_completed(credentials)
            return self.async_update_reload_and_abort(
                entry, data_updates=self._entry_data(credentials, account),
            )

        await self.async_set_unique_id(account, raise_on_progress=False)
        # An entry not loaded since 0.1.0 (a disabled one, say) still holds the
        # email as its unique id, which the key alone would not match.
        if any(
            _unmigrated_for(other.unique_id, account)
            for other in self._async_current_entries(include_ignore=False)
        ):
            return self.async_abort(reason="already_configured")
        self._abort_if_unique_id_configured()

        # The sign-in that reaches the shared page last is kept; any other
        # open one for this account is dropped silently.
        for other in self._async_in_progress(
            include_uninitialized=True, match_context={"unique_id": account}
        ):
            # Defensive: a reauth flow cannot match here, since its entry exists
            # and the checks above have already aborted this flow.
            if other["context"]["source"] != SOURCE_REAUTH:
                self.hass.config_entries.flow.async_abort(other["flow_id"])

        return await self.async_step_devices_and_scenes()

    async def async_step_devices_and_scenes(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Setup's last page. Both lists come back here."""
        return self._show_choices(
            "devices_and_scenes", self._choices, ["finish"], no_device_choice="None chosen")

    async def async_step_devices(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Tick devices, starting from none: opting in beats opting out of a long list.

        A page without a list submits nothing and goes back too. A form has no
        Back button, and closing the dialog would lose the sign-in.
        """
        if user_input is not None:
            self._choices.update(user_input)
            return await self.async_step_devices_and_scenes()
        return await self._async_device_list(self._choices.get(CONF_INCLUDE_ENDPOINTS, []))

    async def async_step_scenes(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Tick scenes, starting from none."""
        if user_input is not None:
            if CONF_INCLUDE_SCENES in user_input:
                self._choices.update(
                    _scene_options(user_input[CONF_INCLUDE_SCENES], self._offered_scenes or {}))
            return await self.async_step_devices_and_scenes()
        return await self._async_scene_list({
            key: AlexaScene(key, name)
            for key, name in self._choices.get(CONF_SCENE_NAMES, {}).items()
        })

    async def _async_read_devices(self) -> dict[str, Any]:
        """The list read at sign-in, or a new read when that one has nothing to offer."""
        if not endpoint_choices(self._endpoints or {}):
            async with self._signed_in(self._direct_credentials) as session:
                self._endpoints = await session.async_get_endpoints()
        return self._endpoints

    async def _async_read_scenes(self) -> dict[str, AlexaScene]:
        """The scenes, read once; again only while there are none."""
        if self._offered_scenes:
            return self._offered_scenes
        async with self._signed_in(self._direct_credentials) as session:
            return await session.async_get_scenes()

    async def async_step_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Write the entry. ``_async_finalize`` made the account key this flow's unique id."""
        credentials = self._direct_credentials
        self._signin_completed(credentials)
        return self.async_create_entry(
            # No email in the title either: the title is stored with the entry.
            title="Works with Alexa",
            data=self._entry_data(credentials, self.unique_id),
            # The device choice is always stored: a missing one means every device.
            options={
                CONF_INCLUDE_ENDPOINTS: [], CONF_INCLUDE_SCENES: [], CONF_SCENE_NAMES: {},
                **self._choices,
            },
        )

    # --- reauth -------------------------------------------------------------

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Recover the existing account through browser sign-in, on the server it uses."""
        await async_enable_evidence_logging(self.hass)
        auth_event("reauth.flow_started")
        self._start_sign_in(entry_data.get(CONF_URL, DEFAULT_DOMAIN))
        return await self.async_step_direct_redirect()

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> "WorksWithAlexaOptionsFlow":
        return WorksWithAlexaOptionsFlow()


class WorksWithAlexaOptionsFlow(_SharedPages, OptionsFlowWithReload):
    """The gear: devices, scenes, the polling interval and a new sign-in."""

    def _signin_entry(self) -> ConfigEntry:
        return self.config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The page setup ended with, showing what is stored."""
        event(_LOGGER, "options.opened", entry_id=self.config_entry.entry_id)
        return self._show_choices(
            "init", self.config_entry.options, ["polling", "sign_in"],
            # An entry from before choices were always stored uses every device.
            no_device_choice="All", seconds=str(scan_interval(self.config_entry)),
        )

    async def async_step_sign_in(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Sign in again, on the server the entry uses."""
        self._start_sign_in(self.config_entry.data.get(CONF_URL, DEFAULT_DOMAIN))
        auth_event("signin.started", entry_id=self.config_entry.entry_id,
                   method="direct_browser", interactive=True)
        return await self.async_step_direct_redirect()

    async def _async_finalize(
        self, credentials: dict[str, Any], account: str
    ) -> ConfigFlowResult:
        """Replace the entry's credentials, and nothing else."""
        entry = self.config_entry
        if entry.unique_id != account and not _unmigrated_for(entry.unique_id, account):
            return self.async_abort(reason="wrong_account")
        self._signin_completed(credentials)
        self.hass.config_entries.async_update_entry(
            entry, data={**entry.data, **self._entry_data(credentials, account)})
        # The reload also closes an open "sign in again" prompt. Not through
        # `_save`: it can change the options too, and the entry would reload twice.
        self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return self.async_abort(reason="sign_in_replaced")

    async def async_step_polling(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """How often the device states are read."""
        if user_input is not None:
            return self._save({CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL])})
        return self.async_show_form(
            step_id="polling",
            data_schema=vol.Schema({
                vol.Required(CONF_SCAN_INTERVAL, default=scan_interval(self.config_entry)):
                    NumberSelector(NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL, step=1, mode=NumberSelectorMode.BOX,
                        unit_of_measurement="seconds",
                    )),
            }),
            description_placeholders={
                "default": str(DEFAULT_SCAN_INTERVAL),
                "minimum": str(MIN_SCAN_INTERVAL),
                "delay": str(COMMAND_READ_DELAY),
            },
        )

    async def async_step_devices(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit device checkboxes, from a read of the whole account.

        The coordinator only holds the chosen devices, so it cannot offer the others.
        """
        if self._coordinator is None:
            return self._nothing_listed("devices", "entry_unavailable")
        # Only a form that listed devices submits this key. Saving without it
        # would store an empty choice and remove every device.
        if user_input is not None and CONF_INCLUDE_ENDPOINTS in user_input:
            return self._save({CONF_INCLUDE_ENDPOINTS: user_input[CONF_INCLUDE_ENDPOINTS]})
        # No choice stored means every device is in use today, so that is what
        # the form shows -- otherwise saving would silently drop devices the user
        # never chose to remove.
        return await self._async_device_list(self.config_entry.options.get(CONF_INCLUDE_ENDPOINTS))

    async def async_step_scenes(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit scene checkboxes."""
        if self._coordinator is None:
            self._offered_scenes = None  # Submit on this form lists them again
            return self._nothing_listed("scenes", "entry_unavailable")
        if user_input is not None and self._offered_scenes is not None:
            if CONF_INCLUDE_SCENES not in user_input:
                return self._save({})  # nothing was listed, so nothing changes
            return self._save(
                _scene_options(user_input[CONF_INCLUDE_SCENES], self._offered_scenes))
        return await self._async_scene_list(self._coordinator.selected_scenes)

    @property
    def _coordinator(self) -> Any:
        """The entry's coordinator, or ``None`` while the entry is not loaded."""
        return getattr(self.config_entry, "runtime_data", None)

    async def _async_read_devices(self) -> dict[str, Any]:
        return await self._coordinator.session.async_get_endpoints()

    async def _async_read_scenes(self) -> dict[str, AlexaScene]:
        return await self._coordinator.session.async_get_scenes()

    def _refused(self, err: WorksWithAlexaError) -> ConfigFlowResult | None:
        """Amazon refused the sign-in while listing: ask for a new one and close the page."""
        if not isinstance(err, AuthError):
            return None
        auth_event("reauth.required", level=logging.ERROR, entry_id=self.config_entry.entry_id,
                   stage=err.stage, root_token_rejected=err.root_token_rejected, trigger="options")
        self.config_entry.async_start_reauth(self.hass)
        return self.async_abort(reason="reauth_started")

    def _save(self, changes: dict[str, Any]) -> ConfigFlowResult:
        """Write options, keeping whatever this page did not touch."""
        options: dict[str, Any] = {**self.config_entry.options, **changes}
        if options.get(CONF_SCAN_INTERVAL) == DEFAULT_SCAN_INTERVAL:
            del options[CONF_SCAN_INTERVAL]
        event(_LOGGER, "options.saved", entry_id=self.config_entry.entry_id,
              selected_devices=len(options.get(CONF_INCLUDE_ENDPOINTS, [])),
              selected_scenes=len(options.get(CONF_INCLUDE_SCENES, [])),
              scan_interval=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
        # Only a loaded entry is reloaded. Saved while the entry is not loaded, or
        # in the middle of a reload, the options are stored and apply at its next setup.
        self.automatic_reload = self.config_entry.state is ConfigEntryState.LOADED
        return self.async_create_entry(data=options)
