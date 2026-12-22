"""Every language must offer the same texts as English."""
from __future__ import annotations

import json
import re

import pytest

from conftest import PACKAGE_DIR

TRANSLATIONS = PACKAGE_DIR / "translations"
LANGUAGES = sorted(p.stem for p in TRANSLATIONS.glob("*.json") if p.stem != "en")


def flatten(node, prefix="") -> dict[str, str]:
    if isinstance(node, str):
        return {prefix: node}
    result: dict[str, str] = {}
    for key, value in node.items():
        result.update(flatten(value, f"{prefix}.{key}" if prefix else key))
    return result


def load(path) -> dict[str, str]:
    return flatten(json.loads(path.read_text(encoding="utf-8")))


ENGLISH = load(TRANSLATIONS / "en.json")


def test_expected_languages():
    assert {"cs", "de"} <= set(LANGUAGES)


def test_english_matches_strings_json():
    assert ENGLISH == load(PACKAGE_DIR / "strings.json")


@pytest.mark.parametrize("language", LANGUAGES)
def test_same_keys_as_english(language):
    texts = load(TRANSLATIONS / f"{language}.json")
    assert set(texts) == set(ENGLISH)
    assert all(text.strip() for text in texts.values())


@pytest.mark.parametrize("language", LANGUAGES)
def test_same_placeholders_as_english(language):
    texts = load(TRANSLATIONS / f"{language}.json")
    for key, text in ENGLISH.items():
        assert sorted(re.findall(r"{\w+}", texts[key])) == sorted(re.findall(r"{\w+}", text)), key
