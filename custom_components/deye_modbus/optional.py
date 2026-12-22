"""Controls whose registers not every firmware has.

A control marked ``optional: true`` in the register map is only polled while
its entity is enabled. Everyone else never sends a request for registers their
inverter may not answer. Home Assistant reloads the config entry when an entity
is enabled, so the read-back starts by itself.

This module must not import Home Assistant: the tests load it on its own.
"""
from __future__ import annotations
from typing import Any, Callable


def drop_unused_readbacks(
    sensors: list[dict[str, Any]],
    controls: list[dict[str, Any]],
    is_enabled: Callable[[dict[str, Any]], bool],
) -> list[dict[str, Any]]:
    """Return the sensors without the read-backs of disabled optional controls."""
    unused = {c["read_unique_id"] for c in controls if c.get("optional") and not is_enabled(c)}
    return [s for s in sensors if s["unique_id"] not in unused]
