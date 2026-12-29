"""Constants for the Eurotherm Smart365 integration.

Register map from "SmartComfort 365 - Modbus interface for home automation" Rev.06 (29/08/2023),
shared in https://github.com/indomus/forum/discussions/1439, and Rev.09 (01/08/2026).
Every register used here has the same address and meaning in Rev.05; Rev.06 adds
one table per zone and per module instead of only the offset rule.
Rev.09 (panel software 1.14.0 or later) adds the zone registers 107..111, module
1147, room 1211 and the AIR UNIT blocks, and drops the zone air boost (XX3).
Discovery probes for them, so older panels keep working as before.
"""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "eurotherm_smart365"
MANUFACTURER = "Eurotherm"
MODEL = "SmartComfort 365"

DEFAULT_PORT = 502
DEFAULT_UNIT_ID = 1
DEFAULT_SCAN_INTERVAL = timedelta(seconds=30)

CONF_UNIT_ID = "unit_id"

# System information
REG_SERIAL_HIGH = 50
REG_OUTDOOR_TEMP_WRITE = 57  # RW, valid 1 h, then the panel uses its default
REG_OUTDOOR_TEMP = 58  # RO, the temperature in use
REG_NUM_ZONES = 59

# Zone registers (zone n is at offset ZONE_OFFSET * n)
MAX_ZONES = 8  # Rev.09 allows 6, Rev.06 8: keep 8 for older panels
REG_ZONE_BASE = 100
ZONE_OFFSET = 130
ZONE_BLOCK_LEN = 6  # 100..105
ZONE_ID = 0  # RO, equals the zone index: used to check the address formula
ZONE_OPERATIVE_MODE = 1  # 0 cooling, 1 heating
ZONE_MODE = 2  # 0 home, 1 off, 2 away, 3 holiday (RO)
ZONE_AIR_BOOST = 3  # dropped in Rev.09
ZONE_MODULE_BITMAP = 5
# Rev.09 only, read as a second block (106 is in no table, so it is not read)
ZONE_EXT_FIELD = 7
ZONE_EXT_LEN = 5  # 107..111
ZONE_HEATING_OFFSET = 7  # [0.1 °C] 0..70, how far below target before the air unit helps
ZONE_COOLING_OFFSET = 8  # [0.1 °C] 0..70
ZONE_DEHUM_THRESHOLD = 9  # [% RH] 5..90, in cooling
ZONE_SUSPENSION_STATUS = 10  # RO
ZONE_SUSPENSION_REQUEST = 11  # RW

OPERATIVE_COOLING = 0
OPERATIVE_HEATING = 1

# Manual temperature that emulates OFF for a room, per season
# 10 °C: real panels clamp a lower manual temperature to 10 °C, their own OFF target.
# shortcut: 35 °C in cooling is not yet checked on a real panel; if it clamps, use its limit.
SETBACK = {OPERATIVE_HEATING: 10.0, OPERATIVE_COOLING: 35.0}

ZONE_MODE_HOME = 0
ZONE_MODE_OFF = 1
ZONE_MODE_AWAY = 2
ZONE_MODE_HOLIDAY = 3

# Module (base) registers (module n is at offset MODULE_OFFSET * n)
MAX_MODULES = 8
MODULE_OFFSET = 3260
REG_MODULE_BASE = 1140
MODULE_BLOCK_LEN = 7  # 1140..1146
MODULE_NUM_SENSORS = 2
MODULE_COMM_ERRORS = 3  # 8-bit mask, bit n = sensor n+1 not answering
MODULE_TYPE = 4
MODULE_FLOW_SETPOINT = 5
MODULE_FLOW_TEMP = 6
MODULE_ENERGY_REQUEST = 7  # Rev.09 only: output A13 calling the heat source

# Room registers (room r of module n is at REG_ROOM_BASE + ROOM_OFFSET * r + MODULE_OFFSET * n)
ROOMS_PER_MODULE = 8
REG_ROOM_BASE = 1200
ROOM_OFFSET = 400
ROOM_BLOCK_LEN = 11  # 1200..1210
ROOM_ZONE_ID = 2
ROOM_SENSOR_TYPE = 3
ROOM_SENSOR_ERRORS = 4
ROOM_TEMP = 5
ROOM_HUMIDITY = 6
ROOM_DEWPOINT = 7
ROOM_TARGET_TEMP = 8
ROOM_MODE = 9
ROOM_MANUAL_TEMP = 10
ROOM_WORST = 11  # Rev.09 only: "Worst room" in the manual, which does not say what it means

SENSOR_TYPE_TEMP_HUMIDITY = 2

ROOM_MODE_OFF = 0
ROOM_MODE_AUTO = 1
ROOM_MODE_MANUAL = 2
ROOM_MODE_NAMES = {
    0: "off",
    1: "auto",
    2: "manual",
    3: "manual_temporary",
    4: "party",
    5: "early_bird",
    6: "goodnight",
}

# Air units (Rev.09): ventilation, dehumidification, integration. Unit n at REG_AIR_BASE + AIR_OFFSET * n
MAX_AIR_UNITS = 8
REG_AIR_BASE = 27220
AIR_OFFSET = 70
AIR_BLOCK_LEN = 28  # 27220..27247
AIR_ROOM_MAP_1 = 1
AIR_ROOM_MAP_2 = 2
AIR_OPERATIVE_MODE = 3
AIR_RENEWAL = 4  # feedbacks 4..8, commands 13..17: command = feedback + AIR_COMMAND_SHIFT
AIR_DEHUMIDIFICATION = 5
AIR_INTEGRATION = 6
AIR_SANIFICATION = 7
AIR_LEVEL = 8  # 1..3
AIR_COMMAND_SHIFT = 9
AIR_WATER_INLET_TEMP = 9
AIR_OUTLET_TEMP = 10
AIR_OUTDOOR_TEMP = 11
AIR_SUPPLY_TEMP = 12
AIR_COMMUNICATION = 18  # 0 = error
AIR_ALARMS = range(19, 28)  # bit maps, decoded only in the air unit's own manual
AIR_NOT_AVAILABLE = 32767  # feedback or measurement the unit does not have

# Rev.06 and Rev.09 zone tables: from zone 4 on they break the 130 offset (490, 620, 750,
# 880, 1010), which both still state. Discovery tries the offset first, then the table, and
# keeps the address whose Zone ID register matches.
ZONE_TABLE = (100, 230, 360, 480, 510, 640, 770, 900)

# Register blocks in the diagnostics dump: every address used here plus the zone
# tables printed in Rev.06, to settle which zone formula is right on real panels.
DUMP_BLOCKS = (
    [(52, 8)]  # system registers, without the serial number (50-51): testers post this file
    + [(REG_ZONE_BASE + ZONE_OFFSET * zone, ZONE_BLOCK_LEN) for zone in range(MAX_ZONES)]
    + [(address, ZONE_BLOCK_LEN) for address in ZONE_TABLE[3:]]
    + [(REG_ZONE_BASE + ZONE_OFFSET * zone + ZONE_EXT_FIELD, ZONE_EXT_LEN) for zone in range(MAX_ZONES)]
    + [(address + ZONE_EXT_FIELD, ZONE_EXT_LEN) for address in ZONE_TABLE[3:]]
    + [(REG_MODULE_BASE + MODULE_OFFSET * module, MODULE_BLOCK_LEN) for module in range(MAX_MODULES)]
    + [(REG_MODULE_BASE + MODULE_OFFSET * module + MODULE_ENERGY_REQUEST, 1) for module in range(MAX_MODULES)]
    + [
        (REG_ROOM_BASE + ROOM_OFFSET * room + MODULE_OFFSET * module + field, length)
        for module in range(MAX_MODULES)
        for room in range(ROOMS_PER_MODULE)
        for field, length in ((0, ROOM_BLOCK_LEN), (ROOM_WORST, 1))  # x211 is Rev.09 only
    ]
    + [(REG_AIR_BASE + AIR_OFFSET * unit, AIR_BLOCK_LEN) for unit in range(MAX_AIR_UNITS)]
)

# Sensor error bit mask (register x204)
ERR_DISCONNECTED = 1
ERR_CONDENSATION = 8
ERR_HIGH_HUMIDITY = 16
ERR_TEMP_MEASURE = 32
ERR_HUMIDITY_MEASURE = 64
ERR_HUMIDITY_SCALE = 256
ERR_BATTERY = 512
ERR_SENSOR_FAULT = ERR_DISCONNECTED | ERR_TEMP_MEASURE | ERR_HUMIDITY_MEASURE | ERR_HUMIDITY_SCALE


def zone_address(zone: int, field: int = 0) -> int:
    """Return the register address of a zone field."""
    return REG_ZONE_BASE + ZONE_OFFSET * zone + field


def module_address(module: int, field: int = 0) -> int:
    """Return the register address of a module field."""
    return REG_MODULE_BASE + MODULE_OFFSET * module + field


def air_address(unit: int, field: int = 0) -> int:
    """Return the register address of an air unit field."""
    return REG_AIR_BASE + AIR_OFFSET * unit + field


def room_address(module: int, room: int, field: int = 0) -> int:
    """Return the register address of a room field."""
    return REG_ROOM_BASE + ROOM_OFFSET * room + MODULE_OFFSET * module + field


def to_temperature(raw: int) -> float:
    """Convert a raw [0.1 °C] register value, handling negative values."""
    if raw > 60000:
        raw -= 65536
    return raw / 10


def from_temperature(value: float) -> int:
    """Convert a temperature in °C to a raw [0.1 °C] register value."""
    return round(value * 10) & 0xFFFF
