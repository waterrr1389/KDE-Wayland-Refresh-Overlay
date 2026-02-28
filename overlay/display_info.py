"""Display information helpers for mode refresh rate."""

from __future__ import annotations

import json
import subprocess
from typing import Any


def _normalize_hz(value: Any) -> float | None:
    if value is None:
        return None
    try:
        hz = float(value)
    except (TypeError, ValueError):
        return None
    # Some providers expose mHz.
    if hz > 1000:
        hz /= 1000.0
    if hz <= 0:
        return None
    return hz


def _mode_refresh_from_output(output: dict[str, Any]) -> float | None:
    current_mode = output.get("currentMode")
    if isinstance(current_mode, dict):
        hz = _normalize_hz(current_mode.get("refreshRate"))
        if hz is not None:
            return hz

    current_mode_id = output.get("currentModeId")
    modes = output.get("modes")
    if current_mode_id is not None and isinstance(modes, list):
        current_mode_id = str(current_mode_id)
        for mode in modes:
            if not isinstance(mode, dict):
                continue
            mode_id = mode.get("id")
            if mode_id is None or str(mode_id) != current_mode_id:
                continue
            hz = _normalize_hz(mode.get("refreshRate"))
            if hz is not None:
                return hz
    return None


def get_mode_refresh_hz(screen_name: str) -> float | None:
    """Get current mode refresh rate for a screen via kscreen-doctor."""
    try:
        raw = subprocess.check_output(
            ["kscreen-doctor", "-j"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=1.5,
        )
    except (subprocess.SubprocessError, OSError):
        return None

    if not raw.strip():
        return None

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return None

    outputs: list[Any]
    if isinstance(payload, dict):
        outputs = payload.get("outputs", [])
    elif isinstance(payload, list):
        outputs = payload
    else:
        return None

    for output in outputs:
        if not isinstance(output, dict):
            continue
        if not output.get("enabled", True) or not output.get("connected", True):
            continue
        if output.get("name") != screen_name:
            continue
        return _mode_refresh_from_output(output)
    return None
