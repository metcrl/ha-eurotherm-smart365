"""Save the registers of a real SmartComfort 365 for the tests.

Usage (from the repo root, Home Assistant not needed):
    python tests/dump_panel.py 192.168.1.25 [port] [unit_id]
writes tests/fixtures/real_panel.json, which test_real_panel_dump then uses.
The file contains the serial number: check it before publishing it.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
# Load the client file alone: the package __init__ needs Home Assistant.
_spec = importlib.util.spec_from_file_location(
    "smart365_modbus", ROOT / "custom_components/eurotherm_smart365/modbus.py"
)
modbus = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(modbus)

BLOCKS = (
    [(50, 10)]
    + [(100 + 130 * zone, 6) for zone in range(8)]
    + [(480, 6), (510, 6)]  # zone 4 and 5 addresses as printed in the Rev.06 table
    + [(1140 + 3260 * module, 7) for module in range(8)]
    + [
        (1200 + 400 * room + 3260 * module, 11)
        for module in range(8)
        for room in range(8)
    ]
)


async def dump(host: str, port: int, unit_id: int) -> dict[int, int]:
    client = modbus.Smart365Client(host, port, unit_id)
    registers: dict[int, int] = {}
    try:
        for address, count in BLOCKS:
            try:
                values = await client.read_registers(address, count)
            except modbus.Smart365ModbusException:
                continue  # block not present on this panel
            registers.update(zip(range(address, address + count), values))
    finally:
        await client.close()
    return registers


def main() -> None:
    host = sys.argv[1]
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 502
    unit_id = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    registers = asyncio.run(dump(host, port, unit_id))
    out = ROOT / "tests/fixtures/real_panel.json"
    out.write_text(json.dumps(registers, indent=0, sort_keys=True))
    print(f"{len(registers)} registers saved to {out}")


if __name__ == "__main__":
    main()
