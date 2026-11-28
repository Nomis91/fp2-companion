"""Every translation has the same keys and placeholders as en.json, so no
text falls back to English in another language."""

import json
import re
from pathlib import Path

import pytest

TRANSLATIONS = Path(__file__).parent.parent / "custom_components" / "fp2_companion" / "translations"
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def _flatten(node, prefix=""):
    out = {}
    for key, value in node.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            out.update(_flatten(value, path))
        else:
            out[path] = value
    return out


def _load(name):
    return _flatten(json.loads((TRANSLATIONS / name).read_text(encoding="utf-8")))


OTHERS = sorted(p.name for p in TRANSLATIONS.glob("*.json") if p.name != "en.json")


def test_there_is_a_translation_to_compare():
    assert OTHERS


@pytest.mark.parametrize("name", OTHERS)
def test_same_keys_as_english(name):
    english, other = _load("en.json"), _load(name)
    assert sorted(set(english) - set(other)) == [], f"{name} misses these keys"
    assert sorted(set(other) - set(english)) == [], f"{name} has keys en.json lacks"


@pytest.mark.parametrize("name", OTHERS)
def test_same_placeholders_as_english(name):
    english, other = _load("en.json"), _load(name)
    for key, text in english.items():
        if key in other:
            assert set(PLACEHOLDER.findall(other[key])) == set(PLACEHOLDER.findall(text)), key
