"""A fake SmartComfort 365 speaking Modbus TCP, for tests."""

from __future__ import annotations

import asyncio
import struct


def default_registers() -> dict[int, int]:
    """Registers of a panel with one zone, one module and six rooms."""
    regs = {50: 0x0001, 51: 0x0002, 57: 1024, 58: 120, 59: 1}
    regs.update({100: 0, 101: 1, 102: 0, 103: 0, 104: 1, 105: 0b1})
    regs.update({1140: 0, 1141: 0, 1142: 6, 1143: 0, 1144: 0, 1145: 300, 1146: 285})
    temps = [190, 200, 200, 195, 195, 195]
    for room in range(8):
        base = 1200 + 400 * room
        if room < 6:
            regs.update(
                {
                    base: room, base + 1: 0, base + 2: 0, base + 3: 1, base + 4: 0,
                    base + 5: temps[room], base + 6: 0, base + 7: 0, base + 8: 200,
                    base + 9: 1, base + 10: 210,
                }
            )
        else:
            regs.update({base + i: 0 for i in range(11)})
    return regs


def rev09_registers() -> dict[int, int]:
    """The same panel on software 1.14+ (Modbus Rev.09), with one air unit in slot 1."""
    regs = default_registers()
    # 103 (zone air boost) stays: Rev.09 lists it as "Not used (deprecated)", not removed
    regs.update({107: 70, 108: 15, 109: 60, 110: 0, 111: 0})
    regs[1147] = 1  # module 1 calls the heat source
    regs.update({1211 + 400 * room: int(room == 0) for room in range(8)})
    unit = [0, 0, 0b11, 1,  # id, serves rooms 1-2 (map part 2, as real panels), heating
            1, 0, 32767, 32767, 2,  # renewal on, dehumidification off, no integration/sanification, level 2
            32767, 215, 65536 - 30, 200,  # no water probe, outlet 21.5, outdoor -3.0, supply 20.0
            1, 0, 0, 0, 2,  # commands
            1, 4, 0, 0, 0, 0, 0, 0, 0, 0]  # communication ok, alarm 1 = 4
    regs.update({27220 + i: v for i, v in enumerate(unit)})
    regs.update({27290 + i: 0 for i in range(28)})  # empty slot 2
    return regs


ZONE_TABLE = (100, 230, 360, 480, 510, 640)  # Rev.09 zone tables
AIR_NA = 32767


def full_panel(table_zones: bool) -> FakeSmart365:
    """A fully built Rev.09 panel laid out from the manual: 6 zones (one module each),
    6 modules of 8 rooms, air units in slots 1 and 3 of 8.

    Like a real panel it refuses writes to read-only registers and values outside the
    manual's limits, and its status registers follow the commands written.
    table_zones puts zones 4-6 at the manual's table addresses instead of the 130 offset.
    """
    regs = {50: 0, 51: 4242, 52: 12, 53: 30, 54: 14, 55: 12, 56: 2026, 57: 1024, 58: 85, 59: 6}
    read_only = {50, 51, 58, 59}
    limits = {52: (0, 23), 53: (0, 59), 54: (1, 31), 55: (1, 12)}
    mirror = {57: 58}
    for zone in range(6):
        base = ZONE_TABLE[zone] if table_zones else 100 + 130 * zone
        regs.update({base: zone, base + 1: 1, base + 2: 0, base + 3: 0, base + 4: 1,
                     base + 5: 1 << zone, base + 7: 2, base + 8: 2, base + 9: 65,
                     base + 10: 0, base + 11: 0})
        read_only |= {base, base + 4, base + 5, base + 10}
        limits.update({base + 1: (0, 1), base + 2: (0, 2), base + 7: (0, 70), base + 8: (0, 70),
                       base + 9: (5, 90), base + 11: (0, 1)})
        mirror[base + 11] = base + 10
    for module in range(6):
        base = 1140 + 3260 * module
        regs.update(dict(zip(range(base, base + 8), [module, module, 8, 0, 0, 320, 305, 1])))
        read_only |= set(range(base, base + 8))
        for room in range(8):
            base = 1200 + 400 * room + 3260 * module
            regs.update(dict(zip(range(base, base + 12), [
                room, module, module, 2, 0, 200 + room, 50, 95, 205, 1, 210, int(room == 3)])))
            read_only |= set(range(base, base + 9)) | {base + 11}
            limits[base + 9] = (0, 6)
    for unit in range(8):
        base = 27220 + 70 * unit
        if unit == 0:  # VMC with dehumidifier and all probes
            values = [0, 0, 0b1111, 1, 1, 0, 0, 0, 2, 350, 230, 65536 - 45, 210,
                      1, 0, 0, 0, 2, 1] + [0] * 9
        elif unit == 2:  # renewal only, no probes
            values = [2, 0, 4032, 1, 0,  # rooms 7-12, a value seen on a real panel
                      AIR_NA, AIR_NA, AIR_NA, 1, AIR_NA, AIR_NA, AIR_NA, AIR_NA,
                      0, 0, 0, 0, 1, 1] + [0] * 9
        else:  # empty slot
            values = [unit] + [0] * 27
        regs.update(dict(zip(range(base, base + 28), values)))
        read_only |= set(range(base, base + 13)) | set(range(base + 18, base + 28))
        limits.update({base + f: (0, 1) for f in range(13, 17)})
        limits[base + 17] = (1, 3)
        mirror.update({base + 9 + f: base + f for f in range(4, 9) if values[f] != AIR_NA})
    fake = FakeSmart365(regs)
    fake.read_only, fake.limits, fake.mirror = read_only, limits, mirror
    return fake


class FakeSmart365:
    """Serves FC03/FC06 over TCP from a register dict."""

    def __init__(self, registers: dict[int, int] | None = None) -> None:
        self.registers = registers if registers is not None else default_registers()
        self.writes: list[tuple[int, int]] = []
        self.ignore_writes: set[int] = set()  # registers that silently refuse writes
        self.read_only: set[int] = set()  # writes answered with "illegal data address"
        self.limits: dict[int, tuple[int, int]] = {}  # writes outside: "illegal data value"
        self.mirror: dict[int, int] = {}  # a write also sets this status register
        # Room manual temperatures (x210): a real panel stores 10 °C for anything lower
        self.clamp: dict[int, tuple[int, int]] = {
            a: (100, 0xFFFF) for a in self.registers if a >= 1200 and (a - 1200) % 3260 % 400 == 10
        }
        self.malformed_next = False  # answer the next request with a broken frame
        self.stale_next = False  # send a late reply to an older request before the real one
        self.silent = 0  # requests left unanswered, as a panel that hangs
        self.requests = 0  # requests received, to measure the traffic of a command
        self.delay = 0.0  # seconds before each answer
        self.connections = 0  # open right now: real panels accept few
        self.server: asyncio.base_events.Server | None = None
        self.port = 0

    async def start(self) -> None:
        self.server = await asyncio.start_server(self._handle, "127.0.0.1", 0)
        self.port = self.server.sockets[0].getsockname()[1]

    async def stop(self) -> None:
        assert self.server is not None
        self.server.close()
        self.server.close_clients()
        await self.server.wait_closed()

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.connections += 1
        try:
            while True:
                tid, pid, length, unit = struct.unpack(">HHHB", await reader.readexactly(7))
                pdu = await reader.readexactly(length - 1)
                await asyncio.sleep(self.delay)
                writer.write(self._reply(tid, pid, unit, pdu))
                await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            writer.close()
        finally:
            self.connections -= 1

    def _reply(self, tid: int, pid: int, unit: int, pdu: bytes) -> bytes:
        self.requests += 1
        if self.silent:
            self.silent -= 1
            return b""
        if self.malformed_next:
            self.malformed_next = False
            return struct.pack(">HHHB", tid, pid, 1, unit)  # length 1: no function code
        if self.stale_next:
            self.stale_next = False
            # A one-register read answer (999) carrying the previous transaction id
            stale = struct.pack(">HHHBBBH", (tid - 1) & 0xFFFF, pid, 5, unit, 0x03, 2, 999)
            return stale + self._reply(tid, pid, unit, pdu)
        fc = pdu[0]
        if fc == 0x03:
            address, count = struct.unpack(">HH", pdu[1:5])
            if any(a not in self.registers for a in range(address, address + count)):
                body = bytes([0x83, 0x02])
            else:
                values = [self.registers[a] for a in range(address, address + count)]
                body = bytes([0x03, count * 2]) + struct.pack(f">{count}H", *values)
        elif fc == 0x06:
            address, value = struct.unpack(">HH", pdu[1:5])
            low, high = self.limits.get(address, (0, 0xFFFF))
            if address not in self.registers or address in self.read_only:
                body = bytes([0x86, 0x02])
            elif not low <= value <= high:
                body = bytes([0x86, 0x03])
            else:
                if address not in self.ignore_writes:
                    low, high = self.clamp.get(address, (0, 0xFFFF))
                    self.registers[address] = min(max(value, low), high)
                    if address in self.mirror:
                        self.registers[self.mirror[address]] = value
                self.writes.append((address, value))
                body = pdu
        else:
            body = bytes([fc | 0x80, 0x01])
        return struct.pack(">HHHB", tid, pid, len(body) + 1, unit) + body
