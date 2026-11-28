"""The card ships inside the integration (decision 29), so both carry the same
version. The browser fetches the card with the integration's version in `?v=`,
and the card prints its own in the console, so the two must agree."""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..", "custom_components",
                    "fp2_companion")


def test_the_card_and_the_integration_have_one_version():
    with open(os.path.join(ROOT, "manifest.json")) as fh:
        version = json.load(fh)["version"]
    with open(os.path.join(ROOT, "www", "fp2-companion-card.js")) as fh:
        found = re.findall(r"^const CARD_VERSION = '([^']+)';$", fh.read(), re.M)
    assert found == [version]
