"""Numbers for the Eurotherm Smart365 integration."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    REG_OUTDOOR_TEMP,
    ZONE_COOLING_OFFSET,
    ZONE_DEHUM_THRESHOLD,
    ZONE_HEATING_OFFSET,
    from_temperature,
    to_temperature,
    zone_address,
)
from .coordinator import Smart365ConfigEntry, Smart365Coordinator
from .entity import Smart365Entity, Smart365ZoneEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Smart365ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the outdoor temperature input and the Rev.09 zone settings."""
    coordinator = entry.runtime_data
    entities: list[NumberEntity] = [OutdoorTemperatureInput(coordinator)]
    if coordinator.topology.rev09:
        for zone in coordinator.topology.zones:
            entities += [
                IntegrationOffset(coordinator, zone, "heating_integration_offset", ZONE_HEATING_OFFSET),
                IntegrationOffset(coordinator, zone, "cooling_integration_offset", ZONE_COOLING_OFFSET),
                DehumidificationThreshold(coordinator, zone),
            ]
    async_add_entities(entities)


class OutdoorTemperatureInput(Smart365Entity, NumberEntity):
    """Feed the panel an outdoor temperature (register 58).

    Per the manual each write is valid for 1 hour, after which the panel falls
    back to its default: repeat the write from an automation at least hourly.
    """

    _attr_translation_key = "outdoor_temperature_input"
    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = -50
    _attr_native_max_value = 60
    _attr_native_step = 0.1
    _attr_mode = NumberMode.BOX
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: Smart365Coordinator) -> None:
        super().__init__(coordinator, "outdoor_temperature_input")

    @property
    def native_value(self) -> float | None:
        raw = self.coordinator.data.outdoor_temp_raw
        return None if raw is None else to_temperature(raw)

    async def async_set_native_value(self, value: float) -> None:
        # Register 58 reads back the temperature in use, not the one written: no check.
        await self.coordinator.async_write(
            REG_OUTDOOR_TEMP, from_temperature(value), verify=False
        )


class IntegrationOffset(Smart365ZoneEntity, NumberEntity):
    """How far the room may drift from its target before the air units help (0..0.7 °C)."""

    # No temperature device class: HA would convert this difference as an absolute value in °F
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = 0
    _attr_native_max_value = 0.7
    _attr_native_step = 0.1
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Smart365Coordinator, zone: int, key: str, field: int) -> None:
        super().__init__(coordinator, zone, key)
        self._zone_field = field
        self._attr_translation_key = key
        # Only useful with air units: hidden on systems without them
        self._attr_entity_registry_enabled_default = bool(coordinator.topology.air_units)

    @property
    def native_value(self) -> float:
        return self.zone_regs[self._zone_field] / 10

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_write(zone_address(self.zone, self._zone_field), round(value * 10))


class DehumidificationThreshold(Smart365ZoneEntity, NumberEntity):
    """Relative humidity above which the zone dehumidifies in cooling (5..90 %)."""

    _attr_translation_key = "dehumidification_threshold"
    _attr_device_class = NumberDeviceClass.HUMIDITY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_min_value = 5
    _attr_native_max_value = 90
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX
    _attr_entity_category = EntityCategory.CONFIG
    _zone_field = ZONE_DEHUM_THRESHOLD

    def __init__(self, coordinator: Smart365Coordinator, zone: int) -> None:
        super().__init__(coordinator, zone, "dehumidification_threshold")
        self._attr_entity_registry_enabled_default = bool(coordinator.topology.air_units)

    @property
    def native_value(self) -> int:
        return self.zone_regs[ZONE_DEHUM_THRESHOLD]

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_write(zone_address(self.zone, ZONE_DEHUM_THRESHOLD), round(value))
