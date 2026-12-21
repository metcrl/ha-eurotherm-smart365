"""Switches for the Eurotherm Smart365 integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    AIR_COMMAND_SHIFT,
    AIR_DEHUMIDIFICATION,
    AIR_INTEGRATION,
    AIR_NOT_AVAILABLE,
    AIR_RENEWAL,
    AIR_SANIFICATION,
    ZONE_AIR_BOOST,
    ZONE_SUSPENSION_REQUEST,
    ZONE_SUSPENSION_STATUS,
    air_address,
)
from .coordinator import Smart365ConfigEntry, Smart365Coordinator
from .entity import Smart365AirUnitEntity, Smart365ZoneEntity

AIR_FUNCTIONS = {
    AIR_RENEWAL: "renewal",
    AIR_DEHUMIDIFICATION: "dehumidification",
    AIR_INTEGRATION: "integration",
    AIR_SANIFICATION: "sanification",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Smart365ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up zone and air unit switches."""
    coordinator = entry.runtime_data
    topology = coordinator.topology
    entities: list[SwitchEntity] = []
    for zone in topology.zones:
        if topology.rev09:
            entities.append(ZoneSuspensionSwitch(coordinator, zone))
        else:
            entities.append(AirBoostSwitch(coordinator, zone))  # dropped in Rev.09
    for unit in topology.air_units:
        regs = coordinator.data.air_units.get(unit)
        entities.extend(
            AirUnitSwitch(coordinator, unit, field, key)
            for field, key in AIR_FUNCTIONS.items()
            if regs is None or regs[field] != AIR_NOT_AVAILABLE  # a unit only has some functions
        )
    async_add_entities(entities)


class AirBoostSwitch(Smart365ZoneEntity, SwitchEntity):
    """Air renewal boost, only useful when air units are installed (panels before Rev.09)."""

    _attr_translation_key = "air_boost"
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: Smart365Coordinator, zone: int) -> None:
        super().__init__(coordinator, zone, "air_boost")

    @property
    def is_on(self) -> bool:
        return self.zone_regs[ZONE_AIR_BOOST] == 1

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.write_zone(ZONE_AIR_BOOST, 1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.write_zone(ZONE_AIR_BOOST, 0)


class ZoneSuspensionSwitch(Smart365ZoneEntity, SwitchEntity):
    """Suspend the zone: state from the status register, command to the request one."""

    _attr_translation_key = "suspension"
    _zone_field = ZONE_SUSPENSION_REQUEST

    def __init__(self, coordinator: Smart365Coordinator, zone: int) -> None:
        super().__init__(coordinator, zone, "suspension")

    @property
    def is_on(self) -> bool:
        return self.zone_regs[ZONE_SUSPENSION_STATUS] == 1

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.write_zone(ZONE_SUSPENSION_REQUEST, 1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.write_zone(ZONE_SUSPENSION_REQUEST, 0)


class AirUnitSwitch(Smart365AirUnitEntity, SwitchEntity):
    """An air unit function: state from its feedback register, command 9 registers later."""

    def __init__(self, coordinator: Smart365Coordinator, unit: int, field: int, key: str) -> None:
        super().__init__(coordinator, unit, key)
        self._field = field
        self._attr_translation_key = key

    @property
    def is_on(self) -> bool | None:
        value = self.air_regs[self._field]
        return None if value == AIR_NOT_AVAILABLE else value == 1

    async def _command(self, value: int) -> None:
        # shortcut: the write is checked by reading the command register back; if the panel
        # clears it once the unit has acted, every command reports "write_rejected". Then pass
        # verify=False here: the state comes from the feedback register anyway.
        await self.coordinator.async_write(
            air_address(self.unit, self._field + AIR_COMMAND_SHIFT), value
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._command(1)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._command(0)
