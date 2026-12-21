"""Binary sensors for the Eurotherm Smart365 integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    AIR_ALARMS,
    AIR_COMMUNICATION,
    AIR_ROOM_MAP_1,
    AIR_ROOM_MAP_2,
    DOMAIN,
    ERR_BATTERY,
    ERR_CONDENSATION,
    ERR_HIGH_HUMIDITY,
    ERR_SENSOR_FAULT,
    MODULE_COMM_ERRORS,
    MODULE_ENERGY_REQUEST,
    ROOM_SENSOR_ERRORS,
    ROOM_WORST,
    SENSOR_TYPE_TEMP_HUMIDITY,
)
from .coordinator import Room, Smart365ConfigEntry, Smart365Coordinator
from .entity import Smart365AirUnitEntity, Smart365Entity, Smart365RoomEntity


@dataclass(frozen=True, kw_only=True)
class RoomErrorDescription(BinarySensorEntityDescription):
    """Describes a binary sensor built from the room error bit mask."""

    mask: int
    needs_humidity: bool = False


ROOM_ERRORS = (
    RoomErrorDescription(
        key="battery",
        device_class=BinarySensorDeviceClass.BATTERY,
        entity_category=EntityCategory.DIAGNOSTIC,
        mask=ERR_BATTERY,
    ),
    RoomErrorDescription(
        key="sensor_fault",
        translation_key="sensor_fault",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        mask=ERR_SENSOR_FAULT,
    ),
    RoomErrorDescription(
        key="condensation",
        translation_key="condensation",
        device_class=BinarySensorDeviceClass.MOISTURE,
        mask=ERR_CONDENSATION,
        needs_humidity=True,
    ),
    RoomErrorDescription(
        key="high_humidity",
        translation_key="high_humidity",
        mask=ERR_HIGH_HUMIDITY,
        needs_humidity=True,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Smart365ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator = entry.runtime_data
    entities: list[BinarySensorEntity] = [
        ModuleCommErrorSensor(coordinator, module) for module in coordinator.topology.modules
    ]
    entities.extend(
        RoomErrorSensor(coordinator, room, description)
        for room in coordinator.topology.rooms
        for description in ROOM_ERRORS
        if room.sensor_type == SENSOR_TYPE_TEMP_HUMIDITY or not description.needs_humidity
    )
    if coordinator.topology.rev09:
        entities.extend(
            ModuleEnergyRequestSensor(coordinator, module) for module in coordinator.topology.modules
        )
        entities.extend(WorstRoomSensor(coordinator, room) for room in coordinator.topology.rooms)
    for unit in coordinator.topology.air_units:
        entities += [AirCommunicationSensor(coordinator, unit), AirAlarmSensor(coordinator, unit)]
    async_add_entities(entities)


class RoomErrorSensor(Smart365RoomEntity, BinarySensorEntity):
    """A flag from the room sensor error mask."""

    entity_description: RoomErrorDescription

    def __init__(
        self, coordinator: Smart365Coordinator, room: Room, description: RoomErrorDescription
    ) -> None:
        super().__init__(coordinator, room, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        return bool(self.room_regs[ROOM_SENSOR_ERRORS] & self.entity_description.mask)


class ModuleCommErrorSensor(Smart365Entity, BinarySensorEntity):
    """On when a module (base) lost contact with one of its room sensors."""

    _attr_translation_key = "sensor_comm_error"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: Smart365Coordinator, module: int) -> None:
        super().__init__(coordinator, f"module{module}_comm_error")
        self._module = module
        self._attr_translation_placeholders = {"module": str(module + 1)}

    @property
    def _mask(self) -> int | None:
        regs = self.coordinator.data.modules.get(self._module)
        return None if regs is None else regs[MODULE_COMM_ERRORS]

    @property
    def available(self) -> bool:
        return super().available and self._mask is not None

    @property
    def is_on(self) -> bool:
        return bool(self._mask)

    @property
    def extra_state_attributes(self) -> dict[str, list[int]]:
        mask = self._mask or 0
        return {"failed_sensors": [i + 1 for i in range(8) if mask & (1 << i)]}


class ModuleEnergyRequestSensor(Smart365Entity, BinarySensorEntity):
    """On while a module (base) calls the heat source through output A13."""

    _attr_translation_key = "energy_request"
    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator: Smart365Coordinator, module: int) -> None:
        super().__init__(coordinator, f"module{module}_energy_request")
        self._module = module
        self._attr_translation_placeholders = {"module": str(module + 1)}

    @property
    def available(self) -> bool:
        regs = self.coordinator.data.modules.get(self._module)
        return super().available and regs is not None and len(regs) > MODULE_ENERGY_REQUEST

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.modules[self._module][MODULE_ENERGY_REQUEST] == 1


class WorstRoomSensor(Smart365RoomEntity, BinarySensorEntity):
    """The panel's per-room "Worst room" flag; meaning undocumented, not the coldest room (tester data)."""

    _attr_translation_key = "worst_room"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: Smart365Coordinator, room: Room) -> None:
        super().__init__(coordinator, room, "worst_room")

    @property
    def available(self) -> bool:
        return super().available and len(self.room_regs) > ROOM_WORST

    @property
    def is_on(self) -> bool:
        return self.room_regs[ROOM_WORST] == 1


class AirCommunicationSensor(Smart365AirUnitEntity, BinarySensorEntity):
    """On when the panel lost contact with the air unit."""

    _attr_translation_key = "air_communication"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: Smart365Coordinator, unit: int) -> None:
        super().__init__(coordinator, unit, "communication")

    @property
    def is_on(self) -> bool:
        return self.air_regs[AIR_COMMUNICATION] == 0

    @property
    def extra_state_attributes(self) -> dict[str, list[str]]:
        # Real panels (tester diagnostics, up to 12 rooms) keep part 1 at 0 and put every room
        # in part 2, despite the manual's 0..255. Bit n = the panel's room n+1, counting rooms
        # module after module (seen with 5+7 and 6+6 rooms): discovery's order. Shown by the
        # room device's name, as the user sees or renamed it.
        # shortcut: part 1 taken as rooms 17-32, unseen; check on a panel with more than 16 rooms.
        regs = self.air_regs
        bits = (regs[AIR_ROOM_MAP_1] << 16) | regs[AIR_ROOM_MAP_2]
        rooms = self.coordinator.topology.rooms
        names = {
            identifier: device.name_by_user or device.name
            for device in dr.async_entries_for_config_entry(
                dr.async_get(self.hass), self.coordinator.config_entry.entry_id
            )
            for identifier in device.identifiers
        }
        return {
            "served_rooms": [
                names.get((DOMAIN, f"{self._entry_id}_room{rooms[n].key}"), str(n + 1))
                if n < len(rooms) else str(n + 1)
                for n in range(32) if bits & (1 << n)
            ]
        }


class AirAlarmSensor(Smart365AirUnitEntity, BinarySensorEntity):
    """On when any of the 9 alarm registers of the air unit is set."""

    _attr_translation_key = "air_alarm"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: Smart365Coordinator, unit: int) -> None:
        super().__init__(coordinator, unit, "alarm")

    @property
    def is_on(self) -> bool:
        return any(self.air_regs[field] for field in AIR_ALARMS)

    @property
    def extra_state_attributes(self) -> dict[str, int]:
        # Bit meanings are in the air unit's own manual: give the raw maps
        return {f"alarm_{field - AIR_ALARMS[0] + 1}": self.air_regs[field] for field in AIR_ALARMS}
