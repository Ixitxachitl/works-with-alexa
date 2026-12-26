"""The setup pages' pictures and HTML; their words are in ``translations/en.json``.

Home Assistant's validator refuses HTML there, so the tags around the words come in
as placeholders. A page drops a ``data:`` address inside ``<picture>`` and every
attribute of an ``<img>`` but its address and alt text, so the pictures are served
as files that carry their own size.
"""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.const import MAJOR_VERSION, MINOR_VERSION
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.http import current_request
from homeassistant.loader import async_get_integration

from .const import DOMAIN

_FOLDER = Path(__file__).parent / "protected_assets" / "setup_pictures"
_ADDRESS = f"/{DOMAIN}/setup_pictures"
_SERVED = f"{DOMAIN}_setup_pictures"


@callback
def has_first_page() -> bool:
    """Whether Home Assistant's pages keep a ``<picture>``, which the first page needs."""
    return (MAJOR_VERSION, MINOR_VERSION) >= (2026, 11)


class Pictures:
    """The addresses of the served pictures, for one page."""

    def __init__(self, version: str) -> None:
        self._version = version

    def address(self, name: str) -> str:
        """A picture's address. The version in it keeps a browser from showing an older release's."""
        return f"{_ADDRESS}/{name}.svg?v={self._version}"

    def _image(self, name: str) -> str:
        """A picture that only repeats the words beside it, so it has no alt text."""
        return f"<img src='{self.address(name)}' alt=''>"

    def first_page(self) -> dict[str, str]:
        """The logo beside the name, and the fan pair in the drawing that suits the page."""
        return {
            "logo": f"<center>{self._image('intro-logo')}&nbsp;&nbsp;<font size='5'><sup><b>",
            "logo_end": "</b></sup></font></center>",
            "pair": (
                "<center><picture><source media='(prefers-color-scheme: dark)' "
                f"srcset='{self.address('intro-pair-dark')}'>"
                f"<img src='{self.address('intro-pair-light')}' alt='"
            ),
            "pair_end": "'></picture></center>",
            "center": "<center>",
            "center_end": "</center>",
        }

    def server_page(self) -> dict[str, str]:
        """Home Assistant's own green box, and a table of what works and what does not."""

        def row(picture: str, mark: str) -> str:
            return (
                f"<tr><td align='center'>{self._image(picture)}<br>"
                f"{self._image(mark)} <font size='2'>"
            )

        row_end = "</font></td></tr>"
        return {
            "box": "<ha-alert alert-type='success' title='",
            "box_text": "'>",
            "box_end": "</ha-alert>",
            "devices": "<table align='center'>" + row("step1-devices", "step1-yes"),
            "echo": row_end + row("step1-echo", "step1-no"),
            "table_end": row_end + "</table>",
        }

    def sign_in_page(self) -> dict[str, str]:
        """How to copy the address, on the kind of device that asked for the page."""
        name = "signin-copy-phone" if _on_phone() else "signin-copy-desktop"
        return {
            "picture": f"<center><img src='{self.address(name)}' alt='",
            "picture_end": "'></center>",
        }


def _on_phone() -> bool:
    """Whether a phone asked for this page.

    "Mobile" alone does not say so: Home Assistant's iOS app adds it on an iPad
    too, where the address bar is at the top as on a computer. No request, as when
    Home Assistant opens its own prompt, counts as a computer; the page is drawn
    again when the user opens it.
    """
    request = current_request.get()
    agent = request.headers.get("User-Agent", "") if request is not None else ""
    return "iPhone" in agent or ("Android" in agent and "Mobile" in agent)


async def async_pictures(hass: HomeAssistant) -> Pictures:
    """Serve the folder, once per Home Assistant run, and return its addresses."""
    if _SERVED not in hass.data:
        hass.data[_SERVED] = True  # before the wait, so two open dialogs register it once
        await hass.http.async_register_static_paths(
            [StaticPathConfig(_ADDRESS, str(_FOLDER), cache_headers=False)]
        )
    integration = await async_get_integration(hass, DOMAIN)
    return Pictures(str(integration.version))
