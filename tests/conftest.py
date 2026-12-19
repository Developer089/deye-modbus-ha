"""Load the integration's pure-Python modules without Home Assistant.

``custom_components/deye_modbus/__init__.py`` imports Home Assistant, so the
modules under test are loaded straight from their files instead.
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest
import yaml

PACKAGE_DIR = pathlib.Path(__file__).resolve().parent.parent / "custom_components" / "deye_modbus"
MAP_PATH = PACKAGE_DIR / "maps" / "sun_3ph_hybrid.yaml"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"deye_modbus_{name}", PACKAGE_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def models():
    return _load("models")


@pytest.fixture(scope="session")
def tou():
    return _load("tou")


@pytest.fixture(scope="session")
def register_map() -> dict:
    with MAP_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


@pytest.fixture
def controls(register_map) -> list[dict]:
    """The map's controls with read-back ids as ``_auto_inject_readbacks`` sets them."""
    result = []
    for control in register_map["controls"]:
        control = dict(control)
        if not control.get("read_unique_id"):
            control["read_unique_id"] = f"rb_{control['unique_id']}"
        result.append(control)
    return result
