"""Numbers for the Eurotherm Smart365 integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    REG_OUTDOOR_TEMP_WRITE,
    ZONE_COOLING_OFFSET,
    ZONE_DEHUM_THRESHOLD,
    ZONE_HEATING_OFFSET,
    from_temperature,
    to_temperature,
)
from .coordinator import Smart365ConfigEntry, Smart365Coordinator
from .entity import Smart365Entity, Smart365ZoneEntity


@dataclass(frozen=True, kw_only=True)
class ZoneSettingDescription(NumberEntityDescription):
    """Describes a Rev.09 zone setting."""

    field: int
    scale: int = 1


# 0..7 °C: how far a room may drift from its target before the air units help. The manual's
# "0..7 [0.1 °C]" reads like 0.7 °C, but every tester panel stores 70 (7.0 °C) for heating.
# No temperature device class: HA would convert this difference as an absolute value in °F.
OFFSET = dict(
    native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    native_min_value=0,
    native_max_value=7,
    native_step=0.1,
    entity_category=EntityCategory.CONFIG,
    scale=10,
)

ZONE_SETTINGS = (
    ZoneSettingDescription(
        key="heating_integration_offset",
        translation_key="heating_integration_offset",
        field=ZONE_HEATING_OFFSET,
        **OFFSET,
    ),
    ZoneSettingDescription(
        key="cooling_integration_offset",
        translation_key="cooling_integration_offset",
        field=ZONE_COOLING_OFFSET,
        **OFFSET,
    ),
    ZoneSettingDescription(  # relative humidity above which the zone dehumidifies in cooling
        key="dehumidification_threshold",
        translation_key="dehumidification_threshold",
        field=ZONE_DEHUM_THRESHOLD,
        device_class=NumberDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        native_min_value=5,
        native_max_value=90,
        native_step=1,
        mode=NumberMode.BOX,
        entity_category=EntityCategory.CONFIG,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Smart365ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the outdoor temperature input and the Rev.09 zone settings."""
    coordinator = entry.runtime_data
    entities: list[NumberEntity] = [OutdoorTemperatureInput(coordinator)]
    if coordinator.topology.rev09:
        entities.extend(
            ZoneSettingNumber(coordinator, zone, description)
            for zone in coordinator.topology.zones
            for description in ZONE_SETTINGS
        )
    async_add_entities(entities)


class OutdoorTemperatureInput(Smart365Entity, NumberEntity):
    """Feed the panel an outdoor temperature (written to 57, shown as read from 58).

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
        # The panel may not adopt it at once (58 is the one in use): no read-back check.
        await self.coordinator.async_write(
            REG_OUTDOOR_TEMP_WRITE, from_temperature(value), verify=False
        )


class ZoneSettingNumber(Smart365ZoneEntity, NumberEntity):
    """A Rev.09 zone setting; the register holds value * scale."""

    entity_description: ZoneSettingDescription

    def __init__(
        self, coordinator: Smart365Coordinator, zone: int, description: ZoneSettingDescription
    ) -> None:
        super().__init__(coordinator, zone, description.key)
        self.entity_description = description
        self._zone_field = description.field
        # Only useful with air units: hidden on systems without them
        self._attr_entity_registry_enabled_default = bool(coordinator.topology.air_units)

    @property
    def native_value(self) -> float:
        return self.zone_regs[self._zone_field] / self.entity_description.scale

    async def async_set_native_value(self, value: float) -> None:
        await self.write_zone(self._zone_field, round(value * self.entity_description.scale))
