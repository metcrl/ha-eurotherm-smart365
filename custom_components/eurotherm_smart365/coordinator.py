"""Data coordinator for the Eurotherm Smart365 integration."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    AIR_BLOCK_LEN,
    AIR_ROOM_MAP_1,
    AIR_ROOM_MAP_2,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_AIR_UNITS,
    MAX_MODULES,
    MAX_ZONES,
    MODULE_BLOCK_LEN,
    MODULE_NUM_SENSORS,
    REG_NUM_ZONES,
    REG_OUTDOOR_TEMP,
    ROOM_MANUAL_TEMP,
    ROOM_MODE,
    ROOM_MODE_AUTO,
    ROOM_MODE_MANUAL,
    ROOM_BLOCK_LEN,
    ROOM_SENSOR_TYPE,
    ROOM_TEMP,
    ROOM_ZONE_ID,
    ROOMS_PER_MODULE,
    SETBACK,
    ZONE_BLOCK_LEN,
    ZONE_DEHUM_THRESHOLD,
    ZONE_EXT_FIELD,
    ZONE_EXT_LEN,
    ZONE_ID,
    ZONE_MODULE_BITMAP,
    ZONE_OPERATIVE_MODE,
    ZONE_TABLE,
    air_address,
    from_temperature,
    module_address,
    room_address,
    to_temperature,
    zone_address,
)
from .modbus import Smart365Client, Smart365Error, Smart365ModbusException

_LOGGER = logging.getLogger(__name__)

type Smart365ConfigEntry = ConfigEntry[Smart365Coordinator]


def room_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, dict]]:
    """What must survive a restart about the rooms switched off from Home Assistant."""
    return Store(hass, 1, f"{DOMAIN}.{entry_id}")


def _write_failed(err: Smart365Error) -> HomeAssistantError:
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key="write_failed",
        translation_placeholders={"error": str(err)},
    )


@dataclass(frozen=True)
class Room:
    """A room discovered on the system."""

    module: int
    index: int
    zone: int
    sensor_type: int

    @property
    def key(self) -> str:
        """Stable identifier of the room."""
        return f"{self.module}_{self.index}"

    @property
    def label(self) -> dict[str, str]:
        """1-based module and room numbers, as the panel shows them."""
        return {"module": str(self.module + 1), "number": str(self.index + 1)}


@dataclass
class Topology:
    """Zones, modules and rooms present on the system."""

    zones: list[int] = field(default_factory=list)
    modules: list[int] = field(default_factory=list)
    rooms: list[Room] = field(default_factory=list)
    # First register of each zone: the 130 offset or the manual's zone table
    zone_base: dict[int, int] = field(default_factory=dict)
    # Zones found at neither address: reported in Repairs
    bad_zones: list[int] = field(default_factory=list)
    # Panel software 1.14.0+ (Modbus Rev.09): extra zone, module and room registers
    rev09: bool = False
    air_units: list[int] = field(default_factory=list)


@dataclass
class Smart365Data:
    """A snapshot of all polled registers."""

    outdoor_temp_raw: int | None = None
    zones: dict[int, list[int]] = field(default_factory=dict)
    modules: dict[int, list[int]] = field(default_factory=dict)
    rooms: dict[str, list[int]] = field(default_factory=dict)
    air_units: dict[int, list[int]] = field(default_factory=dict)


class Smart365Coordinator(DataUpdateCoordinator[Smart365Data]):
    """Polls the SmartComfort 365 over Modbus TCP."""

    config_entry: Smart365ConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: Smart365ConfigEntry, client: Smart365Client
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
            always_update=False,  # a full panel has 500+ entities: skip them when nothing changed
        )
        self.client = client
        self.topology = Topology()
        # Registry ids of the panel and zone devices, filled in by async_setup_entry
        self.device_ids: dict[str, str] = {}
        # Blocks already reported as unreadable: warned once, then logged at debug level
        self._unreadable: set[int] = set()
        self._missed_poll = False  # the last poll failed and its data was kept
        # Polls started by async_write, counted to tell a writer whether one began after it
        self._poll_lock = asyncio.Lock()
        self._write_polls = 0
        self._store = room_store(hass, entry.entry_id)
        # Rooms switched off from Home Assistant: the OFF temperature it wrote, by room key
        self.off_rooms: dict[str, float] = {}
        # Rooms whose OFF is being written: a poll may have read them just before it
        self.switching_off: set[str] = set()
        # Setpoint each room had before OFF, by room key and season (HVAC mode)
        self.setpoints: dict[str, dict[str, float]] = {}

    def _stored(self) -> dict[str, dict]:
        return {"off_rooms": self.off_rooms, "setpoints": self.setpoints}

    def save_rooms(self) -> None:
        """Save soon: a command on many rooms writes the file once."""
        self._store.async_delay_save(self._stored, 1)

    async def async_close(self) -> None:
        """Save now, as a reload reads the file at once, and close the connection."""
        await self._store.async_save(self._stored())
        await self.client.close()

    async def _async_setup(self) -> None:
        if stored := await self._store.async_load():
            self.off_rooms, self.setpoints = stored["off_rooms"], stored["setpoints"]
        try:
            self.topology = await discover(self.client)
        except Smart365Error as err:
            raise UpdateFailed(f"Discovery failed: {err}") from err
        _LOGGER.debug("Discovered topology: %s", self.topology)
        issue_id = f"zone_address_{self.config_entry.entry_id}"
        if self.topology.bad_zones:
            ir.async_create_issue(
                self.hass, DOMAIN, issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="zone_address",
                translation_placeholders={
                    "zones": ", ".join(str(zone + 1) for zone in self.topology.bad_zones)
                },
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    async def _async_update_data(self) -> Smart365Data:
        client = self.client
        data = Smart365Data()
        try:
            data.outdoor_temp_raw = (await client.read_registers(REG_OUTDOOR_TEMP, 1))[0]
            rev09 = self.topology.rev09
            for zone in self.topology.zones:
                base = self.zone_address(zone)
                await self._read_block(data.zones, zone, base, ZONE_BLOCK_LEN)
                if rev09 and zone in data.zones:
                    ext: dict[int, list[int]] = {}
                    await self._read_block(ext, zone, base + ZONE_EXT_FIELD, ZONE_EXT_LEN)
                    if zone in ext:
                        # 106 is in no table and is not read: pad it so fields index by offset
                        data.zones[zone] += [0, *ext[zone]]
            for module in self.topology.modules:
                await self._read_block(
                    data.modules, module, module_address(module), MODULE_BLOCK_LEN + rev09
                )
            for room in self.topology.rooms:
                await self._read_block(
                    data.rooms, room.key, room_address(room.module, room.index),
                    ROOM_BLOCK_LEN + rev09,
                )
            for unit in self.topology.air_units:
                await self._read_block(data.air_units, unit, air_address(unit), AIR_BLOCK_LEN)
        except Smart365Error as err:
            # Real panels miss a single poll now and then (one did 19 times in 6 days, at night):
            # keep the last data once, so entities only go unavailable when the next poll fails too
            if self.data is not None and not self._missed_poll:
                self._missed_poll = True
                _LOGGER.debug("Poll failed, keeping the last data for one cycle: %s", err)
                return self.data
            raise UpdateFailed(str(err)) from err
        self._missed_poll = False
        await self._keep_off_rooms_off(data)
        return data

    def zone_address(self, zone: int, field: int = 0) -> int:
        """Return the register address of a zone field, as found by discovery."""
        return self.topology.zone_base.get(zone, zone_address(zone)) + field

    async def _keep_off_rooms_off(self, data: Smart365Data) -> None:
        """Move rooms switched off from HA to the current season's OFF temperature.

        Otherwise, after a season change made anywhere (HA, panel, app), a room
        left at 10 °C would be cooled to 10 °C, or one at 35 °C heated to 35 °C.
        Checked on every poll, so a change made while HA was down is caught too.
        A room someone has since changed elsewhere is no longer ours: forget it.
        """
        for room in self.topology.rooms:
            zone_regs = data.zones.get(room.zone)
            room_regs = data.rooms.get(room.key)
            if zone_regs is None or room_regs is None:
                continue
            if room.key not in self.off_rooms or room.key in self.switching_off:
                continue
            manual = to_temperature(room_regs[ROOM_MANUAL_TEMP])
            if room_regs[ROOM_MODE] == ROOM_MODE_AUTO or manual != self.off_rooms[room.key]:
                del self.off_rooms[room.key]
                self.save_rooms()
                continue
            setback = SETBACK.get(zone_regs[ZONE_OPERATIVE_MODE])
            if setback in (None, manual) or room_regs[ROOM_MODE] != ROOM_MODE_MANUAL:
                continue
            address = room_address(room.module, room.index, ROOM_MANUAL_TEMP)
            try:
                await self.client_write(address, from_temperature(setback))
            except HomeAssistantError as err:
                _LOGGER.warning("Module %s room %s: cannot keep it off after the season change: %s",
                                room.module + 1, room.index + 1, err)
            else:
                room_regs[ROOM_MANUAL_TEMP] = from_temperature(setback)  # shown OFF at once
                self.off_rooms[room.key] = setback
                self.save_rooms()

    async def _read_block(self, store: dict, key: object, address: int, count: int) -> None:
        """Read a block; a Modbus exception only makes that block unavailable."""
        try:
            store[key] = await self.client.read_registers(address, count)
        except Smart365ModbusException as err:
            log = _LOGGER.debug if address in self._unreadable else _LOGGER.warning
            self._unreadable.add(address)
            log("Registers %s..%s not readable: %s", address, address + count - 1, err)
        else:
            self._unreadable.discard(address)

    async def client_read(self, address: int, count: int) -> list[int]:
        """Read registers for a command, with an error the user can read."""
        try:
            return await self.client.read_registers(address, count)
        except Smart365Error as err:
            raise _write_failed(err) from err

    async def client_write(self, address: int, value: int, verify: bool = True) -> None:
        """Write a register without refreshing, reading it back unless verify is False."""
        try:
            await self.client.write_register(address, value)
        except Smart365Error as err:
            raise _write_failed(err) from err
        actual = (await self.client_read(address, 1))[0] if verify else value
        if actual != value:
            # e.g. zone off or air boost ignored, or a temperature clamped by the panel
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_rejected",
                translation_placeholders={
                    "address": str(address), "value": str(value), "actual": str(actual)
                },
            )

    async def async_write(self, address: int, value: int, verify: bool = True) -> None:
        """Write a register, then wait for a poll that started after the write.

        Not debounced: checks such as "zone off" read this data, so a command right after
        another (zone on, then room on) must see the first one's effect. Writes that end
        while a poll runs share the next one: a command on 48 rooms costs 2 polls, not 48.
        """
        try:
            await self.client_write(address, value, verify)
        finally:
            mark = self._write_polls
            async with self._poll_lock:
                if self._write_polls == mark:  # else a poll began after this write and is done
                    self._write_polls += 1
                    await self.async_refresh()


async def discover(client: Smart365Client) -> Topology:
    """Find zones, modules and rooms configured on the system."""
    topology = Topology()
    num_zones = (await client.read_registers(REG_NUM_ZONES, 1))[0]
    topology.zones = list(range(min(max(num_zones, 1), MAX_ZONES)))

    modules: set[int] = set()
    for zone in topology.zones:
        # Zones 4+ have two addresses in the manual (see ZONE_TABLE): keep the one whose
        # Zone ID matches, else the offset one if readable, flagged for Repairs.
        candidates = list(dict.fromkeys((zone_address(zone), ZONE_TABLE[zone])))
        found: dict[int, list[int]] = {}
        for base in candidates:
            try:
                found[base] = await client.read_registers(base, ZONE_BLOCK_LEN)
            except Smart365ModbusException:
                continue
            if found[base][ZONE_ID] == zone:
                found = {base: found[base]}
                break
        else:
            topology.bad_zones.append(zone)
            _LOGGER.warning("Zone %s: Zone ID not found at %s, readable: %s", zone + 1, candidates,
                            {base: regs[ZONE_ID] for base, regs in found.items()})
        if not found:
            continue
        base, regs = next(iter(found.items()))
        topology.zone_base[zone] = base
        modules.update(m for m in range(MAX_MODULES) if regs[ZONE_MODULE_BITMAP] & (1 << m))
    if not modules:
        modules = {0}
    topology.modules = sorted(modules)

    for module in topology.modules:
        try:
            info = await client.read_registers(module_address(module), MODULE_BLOCK_LEN)
            num_sensors = info[MODULE_NUM_SENSORS]
        except Smart365ModbusException as err:
            _LOGGER.warning("Module %s: registers not readable: %s", module, err)
            num_sensors = 0  # rooms are still found by their sensor type
        readable: dict[int, list[int]] = {}
        for index in range(ROOMS_PER_MODULE):
            try:
                readable[index] = await client.read_registers(
                    room_address(module, index), ROOM_BLOCK_LEN
                )
            except Smart365ModbusException:
                continue
        found = [
            Room(module, index, regs[ROOM_ZONE_ID], regs[ROOM_SENSOR_TYPE])
            for index, regs in readable.items()
            if regs[ROOM_SENSOR_TYPE] != 0
            # A real panel left a sensor type in a slot past its sensor count, reading 0 °C
            and not (0 < num_sensors <= index and regs[ROOM_TEMP] == 0)
        ]
        if not found:
            # Fall back on the sensor count when sensor types are not reported.
            found = [
                Room(module, index, regs[ROOM_ZONE_ID], regs[ROOM_SENSOR_TYPE])
                for index, regs in readable.items()
                if index < num_sensors
            ]
        topology.rooms.extend(found)

    # Rev.09 registers: a panel that answers zeros for unknown registers fails the range check.
    # Polling then reads one more register per module and room: check those blocks too, or
    # a panel without them would lose every room.
    try:
        ext = await client.read_registers(zone_address(0, ZONE_EXT_FIELD), ZONE_EXT_LEN)
        await client.read_registers(module_address(topology.modules[0]), MODULE_BLOCK_LEN + 1)
        if topology.rooms:
            room = topology.rooms[0]
            await client.read_registers(room_address(room.module, room.index), ROOM_BLOCK_LEN + 1)
        topology.rev09 = 5 <= ext[ZONE_DEHUM_THRESHOLD - ZONE_EXT_FIELD] <= 90
    except Smart365ModbusException:
        pass
    if topology.rev09:
        for unit in range(MAX_AIR_UNITS):
            try:
                regs = await client.read_registers(air_address(unit), AIR_BLOCK_LEN)
            except Smart365ModbusException:
                continue
            # shortcut: an installed unit is taken to serve at least one room; the manual
            # says nothing on empty slots. Check against a real panel's diagnostics.
            if regs[AIR_ROOM_MAP_1] or regs[AIR_ROOM_MAP_2]:
                topology.air_units.append(unit)
    return topology
