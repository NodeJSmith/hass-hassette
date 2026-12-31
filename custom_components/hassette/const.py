"""Constants for the Hassette integration."""

from datetime import timedelta
from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "hassette"
MANUFACTURER: Final = "Hassette"
SERVER_DEVICE_NAME: Final = "Hassette"

# The platforms each config entry forwards to. Every one of them also adds the entities app instances declare.
PLATFORMS: Final = (Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR, Platform.SWITCH)

# A new connection checks hassette's TLS certificate unless the user turns it off.
DEFAULT_VERIFY_SSL: Final = True

SCAN_INTERVAL: Final = timedelta(seconds=30)
# A transient failure keeps the previous data while the last good poll is younger than this: one
# missed poll is tolerated, two in a row are not, whatever refreshes happened in between.
TOLERANCE_WINDOW: Final = SCAN_INTERVAL * 1.5
# Refreshes after actions run at once, then at most once per cooldown, so a burst of actions
# coalesces into about two polls and a toggled switch shows its new state within a second.
ACTION_REFRESH_COOLDOWN: Final = 1.0

# An action waits for any apps already starting or stopping, then answers once its own app has finished. An app's
# instances start one after another, each with its own startup timeout (20 s by default), so 120 s covers typical
# apps, not every one. The action still runs if this gives up. Polling keeps the client default.
ACTION_TIMEOUT: Final = 120.0

# No app_key can contain "-", so neither this identifier nor any "{app_key}-{key}" unique_id collides.
SERVER_DEVICE_ID: Final = "-server"

# The Repairs issue id, and its key under "issues" in translations/en.json.
ISSUE_UNSUPPORTED_VERSION: Final = "unsupported_version"
UPGRADE_DOCS_URL: Final = "https://hassette.readthedocs.io/en/stable/pages/operating/upgrading/"

# Exception text from app code is shown in toasts and attributes; keep it to a readable length.
MAX_DETAIL_LENGTH: Final = 300

# The Supervisor slug of the add-on an entry was discovered from. Only entries holding one re-read the
# add-on's discovery info when hassette rejects the token or can't be reached.
CONF_ADDON_SLUG: Final = "addon_slug"
# Supervisor prefixes an add-on's slug with a hash of its repository (or "local"), so match the suffix. Any
# repository's add-on slugged "hassette" matches; the user confirms before pairing, and a refresh reads only
# the slug stored at pairing.
ADDON_SLUG_SUFFIX: Final = "_hassette"
# The name AddonManager puts in its log and error messages.
ADDON_NAME: Final = "Hassette"

# The status sensor's extra state attributes.
ATTR_SERVER_STATUS: Final = "server_status"
ATTR_ERROR_MESSAGE: Final = "error_message"

# The hassette.send action (Home Assistant's code still calls actions services) fires EVENT_MESSAGE with
# its ATTR_NAME and ATTR_DATA fields. hassette publishes it to apps as the topic "hass.event.hassette_message".
SERVICE_SEND: Final = "send"
# How long hassette.send waits for hassette's health before refusing to send.
SEND_HEALTH_TIMEOUT: Final = 4.0
EVENT_MESSAGE: Final = "hassette_message"
ATTR_NAME: Final = "name"
ATTR_DATA: Final = "data"
