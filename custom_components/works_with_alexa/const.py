"""Constants for the Works with Alexa integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "works_with_alexa"

# Deliberately no Home Assistant imports in this module, so it and the pure
# modules that import it (protocol.py, enrollment.py, session_auth.py, api.py)
# import without Home Assistant. PLATFORMS lives in __init__.py for the same
# reason.

# --- Amazon device registration -------------------------------------------------
# The iOS Alexa app. Both alexa-cookie2 and alexapy register as this device type,
# which is why a refresh token minted by one is usable by the other (ref/10).
DEVICE_TYPE: Final = "A2IVLV5VM2W81"
APP_NAME: Final = "Amazon Alexa"
APP_VERSION: Final = "2.2.556530.0"
# Sent to Amazon's token and cookie exchanges (api.amazon.com, www.amazon.com).
USER_AGENT: Final = (
    "AmazonWebView/AmazonAlexa/2.2.663733.0/iOS/18.5/iPhone"
)
# Sent to every alexa.<domain> request: the API and the CSRF pages. Since
# 2026-11 Amazon's edge refuses older app agents on the GraphQL endpoint with a
# 403 HTML page. This is the Alexa app's own agent, as alexa-remote and openHAB's
# amazonechocontrol send it.
API_USER_AGENT: Final = "AppleWebKit PitanguiBridge/2.2.595606.0"
# How Amazon asked clients like this one to identify themselves (issue #11).
# Only on state polls and commands, scene presses included: not on sign-in, the
# CSRF pages, the account lookup or the lists that setup and options show.
CLIENT_HEADER: Final = "x-amzn-client"
CLIENT_ID: Final = "wwaamazondevices"

# --- Endpoints ------------------------------------------------------------------
# Domain must stay consistent with the domain the cookies were issued for, or
# requests fail (ref/00 §2).
DEFAULT_DOMAIN: Final = "amazon.com"
# Domain -> the sign-in page's language. Keys in the flow's dropdown order.
MARKETPLACES: Final = {
    "amazon.com": "en_US",
    "amazon.ca": "en_CA",
    "amazon.de": "de_DE",
    "amazon.es": "es_ES",
    "amazon.fr": "fr_FR",
    "amazon.it": "it_IT",
    "amazon.in": "en_US",
    "amazon.nl": "en_US",
    "amazon.co.jp": "ja_JP",
    "amazon.co.uk": "en_GB",
    "amazon.com.au": "en_AU",
    "amazon.com.br": "pt_BR",
    "amazon.com.mx": "es_MX",
}

GRAPHQL_PATH: Final = "/nexus/v1/graphql"

# The bearer token alone does not satisfy the web API; it wants browser cookies,
# fetched by a separate exchange (ref/04 §1.1.5). Path is on www.<domain>, and
# the response is keyed by the dotted domain, e.g. ".amazon.com".
COOKIE_EXCHANGE_PATH: Final = "/ap/exchangetoken/cookies"

# There is no CSRF endpoint. The first of these that sets a `csrf` cookie wins,
# tried in order against alexa.<domain> (ref/04 §1.1.6).
CSRF_PATHS: Final = (
    "/spa/index.html",
    "/api/language",
    "/api/devices-v2/device?cached=false",
    "/templates/oobe/d-device-pick.handlebars",
    "/api/strings",
)

# --- Config entry keys ----------------------------------------------------------
CONF_URL: Final = "url"
CONF_DIRECTED_ID: Final = "directed_id"
CONF_DEVICE_SERIAL: Final = "device_serial"
CONF_REFRESH_TOKEN: Final = "refresh_token"
CONF_MAC_DMS: Final = "mac_dms"

CONF_SCAN_INTERVAL: Final = "scan_interval"
# The raw layer: endpoints exposed one entity per feature. Absent means all.
# Pre-release entries (before v0.1.0) may still carry "built_endpoints", the
# built layer's option until 2026-09-13, when the assembled Window Fan moved to
# kitbash; it is ignored.
CONF_INCLUDE_ENDPOINTS: Final = "include_endpoints"
CONF_INCLUDE_SCENES: Final = "include_scenes"
# {automation id: name} of the selected scenes, so their buttons are built
# without asking Amazon.
CONF_SCENE_NAMES: Final = "scene_names"

# Stored in an entry only when it is not the default.
DEFAULT_SCAN_INTERVAL: Final = 120
MIN_SCAN_INTERVAL: Final = 60
# The next read after a failed one, and after a second refusal in a row
# (or the entry's own interval, if that is longer).
RETRY_INTERVAL: Final = 60
THROTTLED_INTERVAL: Final = 300
# The read after a command waits this long, so a burst of commands shares one.
COMMAND_READ_DELAY: Final = 5

# Refresh 30 seconds before Amazon's reported access-token expiry.
TOKEN_EXPIRY_MARGIN: Final = 30

# Throttling can be signalled in the response *body* of an HTTP 200 (ref/00 §6),
# not only by an HTTP 429. Compared in lower case. The last one is the end of
# Amazon's UNOFFICIAL_CLIENT_TOO_MANY_REQUESTS.
THROTTLE_MARKERS: Final = (
    "throttlingexception",
    "rate exceeded",
    "too many requests",
    "too_many_requests",
)

# How often Alexa is asked to refresh battery levels, in seconds.
BATTERY_INTERVAL: Final = 900
