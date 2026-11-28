"""The card, served by the integration and loaded in every browser (decision 29).

Up to version 2.0.0 the card was a HACS plugin of its own (decision 25), so a
person could run a card and an integration from different releases. Since
2.1.0 the file ships in `www/` and is served from `CARD_URL`, with the
integration's version in `?v=` so that a browser fetches every new release.

The frontend loads it as an extra module when it starts, before any dashboard
resource, which needs no write to the dashboard resources and works in YAML
mode too. The card defines its element only once, so a separate copy that a
dashboard resource still loads is left unused. That resource is reported as a
repair and never changed, because it belongs to the Marketplace or to the
person who added it.
"""

from __future__ import annotations

import logging
import os
from typing import Any

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.loader import async_get_integration

from .const import DOMAIN, ISSUE_SEPARATE_CARD

_LOGGER = logging.getLogger(__name__)

CARD_FILE = "fp2-companion-card.js"
CARD_URL = f"/{DOMAIN}/{CARD_FILE}"


async def async_setup_card(hass: HomeAssistant) -> None:
    """Serve the card, load it in every browser, and watch the dashboard
    resources for a separate copy. `async_setup` calls this once per Home
    Assistant start, which matters because a static path cannot be
    registered twice."""
    integration = await async_get_integration(hass, DOMAIN)
    path = os.path.join(os.path.dirname(__file__), "www", CARD_FILE)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, path, cache_headers=True)]
    )
    if "frontend" in hass.config.components:
        add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
    else:
        # Every Home Assistant with a user interface loads the frontend, which
        # is an after-dependency, so this is a stripped-down test setup.
        _LOGGER.debug("No frontend, so the card is served but not loaded")

    resources = _resources(hass)
    if resources is None:
        return
    await async_check_separate_card(hass)
    if hasattr(resources, "async_add_listener"):
        # Storage mode: removing the resource clears the repair at once.
        async def _changed(*_args: Any) -> None:
            await async_check_separate_card(hass)

        resources.async_add_listener(_changed)


def loads_card(url: str) -> bool:
    """Whether a dashboard resource loads a copy of the card: the separate
    HACS card, or the copy the AppDaemon app installed up to 1.3.1
    (decision 22), which has the same file name."""
    return url.split("?", 1)[0].endswith(f"/{CARD_FILE}")


async def async_check_separate_card(hass: HomeAssistant) -> None:
    """Raise the repair while a dashboard resource loads a separate copy of
    the card, and take it away once none does."""
    resources = _resources(hass)
    if resources is None:
        return
    if not hass.config_entries.async_entries(DOMAIN):
        # Removed until the next start: the card is still served, but the
        # repair went with the entry.
        ir.async_delete_issue(hass, DOMAIN, ISSUE_SEPARATE_CARD)
        return
    # Loads the storage collection the first time; a YAML one is loaded.
    await resources.async_get_info()
    urls = [
        item["url"]
        for item in resources.async_items()
        if isinstance(item.get("url"), str) and loads_card(item["url"])
    ]
    if not urls:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_SEPARATE_CARD)
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_SEPARATE_CARD,
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_SEPARATE_CARD,
        translation_placeholders={"urls": ", ".join(f"`{url}`" for url in urls)},
    )


def _resources(hass: HomeAssistant) -> Any:
    """The dashboard resources, or None while dashboards are not set up."""
    # Imported here, so that a Home Assistant without dashboards still serves
    # the card.
    from homeassistant.components.lovelace.const import LOVELACE_DATA

    data = hass.data.get(LOVELACE_DATA)
    return None if data is None else data.resources
