"""Wire protocol helpers for Phicomm A1."""

from __future__ import annotations

import json
from typing import Any

from .const import DEFAULT_FOOTER, DEFAULT_HEADER, MSG_TYPE_CONTROL


def create_control_message(
    speed: int | None = None,
    mode: int | None = None,
) -> bytes:
    """Create a control message for the purifier."""
    data: dict[str, int] = {}
    if speed is not None:
        data["speed"] = speed
    if mode is not None:
        data["mode"] = mode

    payload = {"datatype": MSG_TYPE_CONTROL, "data": data}
    return DEFAULT_HEADER + json.dumps(payload, separators=(",", ":")).encode() + DEFAULT_FOOTER


def parse_message(data: bytes) -> dict[str, Any] | None:
    """Parse a purifier message and return its JSON payload."""
    try:
        data_str = data.decode("utf-8", errors="ignore")
        start = data_str.find("{")
        end = data_str.rfind("}")
        if start == -1 or end == -1:
            return None
        return json.loads(data_str[start : end + 1])
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
