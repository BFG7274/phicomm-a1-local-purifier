#!/usr/bin/env python3
"""Self-test for the Phicomm A1 wire protocol helpers."""

from __future__ import annotations

import json
import sys
import types
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "custom_components.phicomm_a1_local_purifier"
PACKAGE_DIR = ROOT / "custom_components" / "phicomm_a1_local_purifier"

package = types.ModuleType(PACKAGE)
package.__path__ = [str(PACKAGE_DIR)]
sys.modules[PACKAGE] = package

for module_name in ("const", "protocol"):
    spec = importlib.util.spec_from_file_location(
        f"{PACKAGE}.{module_name}",
        PACKAGE_DIR / f"{module_name}.py",
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[f"{PACKAGE}.{module_name}"] = module
    spec.loader.exec_module(module)

from custom_components.phicomm_a1_local_purifier.const import (  # noqa: E402
    DEFAULT_FOOTER,
    DEFAULT_HEADER,
    MSG_TYPE_CONTROL,
    MSG_TYPE_MODE,
)
from custom_components.phicomm_a1_local_purifier.protocol import create_control_message, parse_message  # noqa: E402


def create_status_message(speed: int, mode: int) -> bytes:
    """Create a mock A1 status message."""
    payload = {"datatype": MSG_TYPE_MODE, "data": {"speed": speed, "mode": mode}}
    return DEFAULT_HEADER + json.dumps(payload).encode() + DEFAULT_FOOTER


def main() -> None:
    """Run protocol checks."""
    status = parse_message(create_status_message(58, 2))
    assert status == {"datatype": MSG_TYPE_MODE, "data": {"speed": 58, "mode": 2}}

    control = parse_message(create_control_message(speed=60, mode=2))
    assert control == {"datatype": MSG_TYPE_CONTROL, "data": {"speed": 60, "mode": 2}}

    assert parse_message(b"not-json") is None

    print("Protocol self-test passed.")


if __name__ == "__main__":
    main()
