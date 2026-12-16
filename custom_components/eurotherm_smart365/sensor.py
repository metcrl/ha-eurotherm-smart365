"""Sensors for the Eurotherm Smart365 integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    AIR_NOT_AVAILABLE,
    AIR_OPERATIVE_MODE,
    AIR_OUTDOOR_TEMP,
    AIR_OUTLET_TEMP,
    AIR_SUPPLY_TEMP,
    AIR_WATER_INLET_TEMP,
    MODULE_BLOCK_LEN,
    MODULE_FLOW_SETPOINT,
    MODULE_FLOW_TEMP,
    MODULE_TYPE,
    ROOM_DEWPOINT,
    ROOM_HUMIDITY,
    ROOM_MODE,
    ROOM_MODE_NAMES,
    ROOM_TARGET_TEMP,
    ROOM_TEMP,
    SENSOR_TYPE_TEMP_HUMIDITY,
    to_temperature,
)
from .coordinator import Room, Smart365ConfigEntry, Smart365Coordinator
from .entity import Smart365AirUnitEntity, Smart365Entity, Smart365RoomEntity


@dataclass(frozen=True, kw_only=True)
class RoomSensorDescription(SensorEntityDescription):
    """Describes a room sensor."""

    value_fn: Callable[[list[int]], float | int | str | None]
    needs_humidity: bool = False


TEMPERATURE = dict(
    device_class=SensorDeviceClass.TEMPERATURE,
    state_class=SensorStateClass.MEASUREMENT,
    native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    suggested_display_precision=1,
)

ROOM_SENSORS = (
    RoomSensorDescription(
        key="temperature",
        value_fn=lambda regs: to_temperature(regs[ROOM_TEMP]),
        **TEMPERATURE,
    ),
    RoomSensorDescription(
        key="target_temperature",
        translation_key="target_temperature",
        value_fn=lambda regs: to_temperature(regs[ROOM_TARGET_TEMP]),
        **TEMPERATURE,
    ),
    RoomSensorDescription(
        key="humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda regs: regs[ROOM_HUMIDITY],
        needs_humidity=True,
    ),
    RoomSensorDescription(
        key="dewpoint",
        translation_key="dewpoint",
        value_fn=lambda regs: to_temperature(regs[ROOM_DEWPOINT]),
        needs_humidity=True,
        **TEMPERATURE,
    ),
    RoomSensorDescription(
        key="room_mode",
        translation_key="room_mode",
        device_class=SensorDeviceClass.ENUM,
        options=list(ROOM_MODE_NAMES.values()),
        value_fn=lambda regs: ROOM_MODE_NAMES.get(regs[ROOM_MODE]),
    ),
)

MODULE_TYPES = ["mix", "no_mix"]  # register x144: 0 base with mix control, 1 without
AIR_TEMPERATURES = {
    AIR_WATER_INLET_TEMP: "water_inlet_temperature",
    AIR_OUTLET_TEMP: "air_outlet_temperature",
    AIR_OUTDOOR_TEMP: "air_outdoor_temperature",
    AIR_SUPPLY_TEMP: "air_supply_temperature",
}
AIR_MODES = ["cooling", "heating"]  # register +3: 0 cooling, 1 heating


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Smart365ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [OutdoorTemperatureSensor(coordinator)]
    for module in coordinator.topology.modules:
        # A module without a flow probe always reports 0: skip the sensor.
        if coordinator.data.modules.get(module, [0] * MODULE_BLOCK_LEN)[MODULE_FLOW_TEMP] != 0:
            entities.append(
                ModuleSensor(coordinator, module, "flow_temperature", MODULE_FLOW_TEMP)
            )
        entities.append(ModuleSensor(coordinator, module, "flow_setpoint", MODULE_FLOW_SETPOINT))
        entities.append(ModuleTypeSensor(coordinator, module))
    for room in coordinator.topology.rooms:
        has_humidity = room.sensor_type == SENSOR_TYPE_TEMP_HUMIDITY
        entities.extend(
            RoomSensor(coordinator, room, description)
            for description in ROOM_SENSORS
            if has_humidity or not description.needs_humidity
        )
    for unit in coordinator.topology.air_units:
        regs = coordinator.data.air_units.get(unit)
        entities.append(AirModeSensor(coordinator, unit))
        entities.extend(
            AirTemperatureSensor(coordinator, unit, field, key)
            for field, key in AIR_TEMPERATURES.items()
            if regs is None or regs[field] != AIR_NOT_AVAILABLE  # probe not fitted
        )
    async_add_entities(entities)


class OutdoorTemperatureSensor(Smart365Entity, SensorEntity):
    """Outdoor temperature used by the panel."""

    _attr_translation_key = "outdoor_temperature"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: Smart365Coordinator) -> None:
        super().__init__(coordinator, "outdoor_temperature")

    @property
    def native_value(self) -> float | None:
        raw = self.coordinator.data.outdoor_temp_raw
        return None if raw is None else to_temperature(raw)


class ModuleSensor(Smart365Entity, SensorEntity):
    """Water flow temperature of a module (manifold)."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: Smart365Coordinator, module: int, key: str, field: int) -> None:
        super().__init__(coordinator, f"module{module}_{key}")
        self._module = module
        self._field = field
        self._attr_translation_key = key
        self._attr_translation_placeholders = {"module": str(module + 1)}

    @property
    def available(self) -> bool:
        return super().available and self._module in self.coordinator.data.modules

    @property
    def native_value(self) -> float | None:
        return to_temperature(self.coordinator.data.modules[self._module][self._field])


class ModuleTypeSensor(Smart365Entity, SensorEntity):
    """Whether a module (base) drives a mixing valve."""

    _attr_translation_key = "module_type"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = MODULE_TYPES
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: Smart365Coordinator, module: int) -> None:
        super().__init__(coordinator, f"module{module}_type")
        self._module = module
        self._attr_translation_placeholders = {"module": str(module + 1)}

    @property
    def available(self) -> bool:
        return super().available and self._module in self.coordinator.data.modules

    @property
    def native_value(self) -> str | None:
        value = self.coordinator.data.modules[self._module][MODULE_TYPE]
        return MODULE_TYPES[value] if value < len(MODULE_TYPES) else None


class RoomSensor(Smart365RoomEntity, SensorEntity):
    """A room measurement."""

    entity_description: RoomSensorDescription

    def __init__(
        self, coordinator: Smart365Coordinator, room: Room, description: RoomSensorDescription
    ) -> None:
        super().__init__(coordinator, room, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | int | str | None:
        return self.entity_description.value_fn(self.room_regs)


class AirTemperatureSensor(Smart365AirUnitEntity, SensorEntity):
    """A temperature measured by an air unit."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: Smart365Coordinator, unit: int, field: int, key: str) -> None:
        super().__init__(coordinator, unit, key)
        self._field = field
        self._attr_translation_key = key

    @property
    def native_value(self) -> float | None:
        # shortcut: the manual gives 0..32767 with no sign rule; the panel-wide one (> 60000
        # is negative) is assumed. Check an outdoor reading below 0 °C on a real unit.
        raw = self.air_regs[self._field]
        if raw == AIR_NOT_AVAILABLE or (self._field == AIR_OUTLET_TEMP and raw == 0):
            # shortcut: units without an outlet probe were seen sending 0, not 32767 (four
            # units, 2026-12); exhaust air is never 0.0 °C. Revisit if a unit really reads 0.
            return None
        return to_temperature(raw)


class AirModeSensor(Smart365AirUnitEntity, SensorEntity):
    """Season the air unit works in."""

    _attr_translation_key = "air_operative_mode"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = AIR_MODES
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: Smart365Coordinator, unit: int) -> None:
        super().__init__(coordinator, unit, "operative_mode")

    @property
    def native_value(self) -> str | None:
        value = self.air_regs[AIR_OPERATIVE_MODE]
        return AIR_MODES[value] if value < len(AIR_MODES) else None
