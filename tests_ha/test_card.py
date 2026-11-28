"""The card the integration serves and loads (decision 29), and the repair for
a dashboard resource that still loads a separate copy."""
import json
import os

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fp2_companion import card
from custom_components.fp2_companion.const import DOMAIN, ISSUE_SEPARATE_CARD

import test_integration
from test_integration import start

# The FP2 paired over HomeKit that every setup here needs.
fp2_device = test_integration.fp2_device

HACS_COPY = "/hacsfiles/fp2-companion-card/fp2-companion-card.js?hacstag=1"
MARKETPLACE_COPY = "/local/community/fp2-companion-card/fp2-companion-card.js?v=1-v2.0.0"
APP_COPY = "/local/fp2-companion/fp2-companion-card.js?v=1.3.1-abc"


def manifest_version() -> str:
    path = os.path.join(os.path.dirname(card.__file__), "manifest.json")
    with open(path) as fh:
        return json.load(fh)["version"]


class FakeResources:
    """The storage collection of dashboard resources, as far as the card
    module reads it."""

    def __init__(self, urls):
        self.items = [{"id": str(i), "url": url, "res_type": "module"}
                      for i, url in enumerate(urls)]
        self.listeners = []

    async def async_get_info(self):
        return {"resources": len(self.items)}

    def async_items(self):
        return list(self.items)

    def async_add_listener(self, listener):
        self.listeners.append(listener)
        return lambda: self.listeners.remove(listener)

    async def remove(self, url):
        self.items = [i for i in self.items if i["url"] != url]
        for listener in list(self.listeners):
            await listener("removed", None, None)


@pytest.fixture
def loaded_urls(hass: HomeAssistant, monkeypatch):
    """The frontend, as far as the card needs it: the extra modules it loads."""
    urls = []
    hass.config.components.add("frontend")
    monkeypatch.setattr(card, "add_extra_js_url",
                        lambda hass, url, es5=False: urls.append(url))
    return urls


@pytest.fixture
def resources(hass: HomeAssistant):
    """Dashboards in storage mode, with the resources a test puts there."""
    from homeassistant.components.lovelace.const import LOVELACE_DATA

    class Data:
        pass

    data = Data()
    data.resources = FakeResources([])
    hass.data[LOVELACE_DATA] = data
    return data.resources


async def setup_with(hass, fp2_device, session) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Aqara FP2 Companion")
    entry.add_to_hass(hass)
    await start(hass, entry)
    return entry


async def test_the_card_is_served_and_loaded_with_the_release(
    hass, fp2_device, session, loaded_urls, hass_client
) -> None:
    entry = await setup_with(hass, fp2_device, session)
    version = manifest_version()
    assert loaded_urls == [f"/{DOMAIN}/fp2-companion-card.js?v={version}"]
    client = await hass_client()
    response = await client.get(f"/{DOMAIN}/fp2-companion-card.js")
    assert response.status == 200
    assert f"const CARD_VERSION = '{version}';" in await response.text()
    await hass.config_entries.async_unload(entry.entry_id)


async def test_a_reload_does_not_register_the_card_twice(
    hass, fp2_device, session, loaded_urls
) -> None:
    entry = await setup_with(hass, fp2_device, session)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(loaded_urls) == 1
    await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize("url", [HACS_COPY, MARKETPLACE_COPY, APP_COPY])
async def test_a_separate_copy_raises_a_repair_until_its_resource_goes(
    hass, fp2_device, session, loaded_urls, resources, url
) -> None:
    resources.items.append({"id": "x", "url": url, "res_type": "module"})
    resources.items.append({"id": "y", "url": "/hacsfiles/other-card/other-card.js",
                            "res_type": "module"})
    entry = await setup_with(hass, fp2_device, session)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SEPARATE_CARD)
    assert issue is not None
    assert issue.translation_placeholders == {"urls": f"`{url}`"}
    assert "other-card" not in issue.translation_placeholders["urls"]

    await resources.remove(url)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SEPARATE_CARD) is None
    await hass.config_entries.async_unload(entry.entry_id)


async def test_no_separate_copy_no_repair(
    hass, fp2_device, session, loaded_urls, resources
) -> None:
    resources.items.append({"id": "y", "url": "/hacsfiles/other-card/other-card.js",
                            "res_type": "module"})
    entry = await setup_with(hass, fp2_device, session)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SEPARATE_CARD) is None
    await hass.config_entries.async_unload(entry.entry_id)


async def test_removing_the_integration_takes_the_card_repair(
    hass, fp2_device, session, loaded_urls, resources
) -> None:
    resources.items.append({"id": "x", "url": HACS_COPY, "res_type": "module"})
    entry = await setup_with(hass, fp2_device, session)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SEPARATE_CARD)
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SEPARATE_CARD) is None
    # A later change to the resources does not bring it back without an entry.
    resources.items.append({"id": "z", "url": APP_COPY, "res_type": "module"})
    for listener in list(resources.listeners):
        await listener("added", "z", None)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_SEPARATE_CARD) is None
