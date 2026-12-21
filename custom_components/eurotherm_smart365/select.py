"""Zone and air unit selects for the Eurotherm Smart365 integration."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    AIR_COMMAND_SHIFT,
    AIR_LEVEL,
    AIR_NOT_AVAILABLE,
    DOMAIN,
    OPERATIVE_COOLING,
    OPERATIVE_HEATING,
    ZONE_MODE,
    ZONE_MODE_AWAY,
    ZONE_MODE_HOLIDAY,
    ZONE_MODE_HOME,
    ZONE_MODE_OFF,
    ZONE_OPERATIVE_MODE,
    air_address,
)
from .coordinator import Smart365ConfigEntry, Smart365Coordinator
from .entity import Smart365AirUnitEntity, Smart365ZoneEntity

ZONE_MODES = {
    ZONE_MODE_HOME: "home",
    ZONE_MODE_OFF: "off",
    ZONE_MODE_AWAY: "away",
    ZONE_MODE_HOLIDAY: "holiday",
}
SEASONS = {OPERATIVE_COOLING: "cooling", OPERATIVE_HEATING: "heating"}
AIR_LEVELS = {1: "level_1", 2: "level_2", 3: "level_3"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Smart365ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up zone and air unit selects."""
    coordinator = entry.runtime_data
    entities: list[SelectEntity] = []
    for zone in coordinator.topology.zones:
        entities.append(ZoneRegisterSelect(coordinator, zone, "zone_mode", ZONE_MODE, ZONE_MODES))
        entities.append(
            ZoneRegisterSelect(coordinator, zone, "season", ZONE_OPERATIVE_MODE, SEASONS)
        )
    for unit in coordinator.topology.air_units:
        regs = coordinator.data.air_units.get(unit)
        if regs is None or regs[AIR_LEVEL] != AIR_NOT_AVAILABLE:
            entities.append(AirLevelSelect(coordinator, unit))
    async_add_entities(entities)


class ZoneRegisterSelect(Smart365ZoneEntity, SelectEntity):
    """A zone register with a fixed set of values."""

    def __init__(
        self,
        coordinator: Smart365Coordinator,
        zone: int,
        key: str,
        field: int,
        values: dict[int, str],
    ) -> None:
        super().__init__(coordinator, zone, key)
        self._field = field
        self._values = values
        self._attr_translation_key = key
        self._attr_options = list(values.values())

    @property
    def current_option(self) -> str | None:
        return self._values.get(self.zone_regs[self._field])

    async def async_select_option(self, option: str) -> None:
        if option == "holiday":
            # Holiday mode is read-only over Modbus: it is set from the panel or app.
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="holiday_read_only"
            )
        value = next(raw for raw, name in self._values.items() if name == option)
        await self.write_zone(self._field, value)


class AirLevelSelect(Smart365AirUnitEntity, SelectEntity):
    """Fan speed of an air unit: state from the feedback, command 9 registers later."""

    _attr_translation_key = "air_level"
    _attr_options = list(AIR_LEVELS.values())

    def __init__(self, coordinator: Smart365Coordinator, unit: int) -> None:
        super().__init__(coordinator, unit, "level")

    @property
    def current_option(self) -> str | None:
        return AIR_LEVELS.get(self.air_regs[AIR_LEVEL])

    async def async_select_option(self, option: str) -> None:
        value = next(raw for raw, name in AIR_LEVELS.items() if name == option)
        # shortcut: read-back of the command register, as AirUnitSwitch._command explains
        await self.coordinator.async_write(
            air_address(self.unit, AIR_LEVEL + AIR_COMMAND_SHIFT), value
        )
