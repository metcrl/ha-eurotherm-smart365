"""Base entities for the Eurotherm Smart365 integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import AIR_COMMAND_SHIFT, DOMAIN, MANUFACTURER, air_address
from .coordinator import Room, Smart365Coordinator


class Smart365Entity(CoordinatorEntity[Smart365Coordinator]):
    """Entity attached to the SmartComfort 365 panel."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: Smart365Coordinator, key: str) -> None:
        super().__init__(coordinator)
        self._entry_id = coordinator.config_entry.unique_id or coordinator.config_entry.entry_id
        self._attr_unique_id = f"{self._entry_id}_{key}"
        # Panel and zone devices are created in async_setup_entry: entities only link to them.
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, self._entry_id)})


class Smart365ZoneEntity(Smart365Entity):
    """Entity attached to a zone."""

    def __init__(self, coordinator: Smart365Coordinator, zone: int, key: str) -> None:
        super().__init__(coordinator, f"zone{zone}_{key}")
        self.zone = zone
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, f"{self._entry_id}_zone{zone}")})

    # Highest zone register the entity reads: Rev.09 fields come from a second block
    _zone_field = 0

    async def write_zone(self, field: int, value: int) -> None:
        """Write a register of this zone, at the address discovery found."""
        await self.coordinator.async_write(self.coordinator.zone_address(self.zone, field), value)

    @property
    def zone_regs(self) -> list[int] | None:
        """Raw registers of this zone."""
        return self.coordinator.data.zones.get(self.zone)

    @property
    def available(self) -> bool:
        regs = self.zone_regs
        return super().available and regs is not None and len(regs) > self._zone_field


class Smart365ModuleEntity(Smart365Entity):
    """Entity of a module (base), shown on the panel device."""

    def __init__(self, coordinator: Smart365Coordinator, module: int, key: str) -> None:
        super().__init__(coordinator, f"module{module}_{key}")
        self._module = module
        self._attr_translation_placeholders = {"module": str(module + 1)}

    @property
    def module_regs(self) -> list[int] | None:
        """Raw registers of this module."""
        return self.coordinator.data.modules.get(self._module)

    @property
    def available(self) -> bool:
        return super().available and self.module_regs is not None


class Smart365RoomEntity(Smart365Entity):
    """Entity attached to a room."""

    def __init__(self, coordinator: Smart365Coordinator, room: Room, key: str) -> None:
        super().__init__(coordinator, f"room{room.key}_{key}")
        self.room = room
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{self._entry_id}_room{room.key}")},
            manufacturer=MANUFACTURER,
            model="Stanza",
            translation_key="room",
            translation_placeholders=room.label,
            via_device_id=coordinator.device_ids.get(
                f"{self._entry_id}_zone{room.zone}", coordinator.device_ids.get(self._entry_id)
            ),
        )

    @property
    def room_regs(self) -> list[int] | None:
        """Raw registers of this room."""
        return self.coordinator.data.rooms.get(self.room.key)

    @property
    def zone_regs(self) -> list[int] | None:
        """Raw registers of the zone this room belongs to."""
        return self.coordinator.data.zones.get(self.room.zone)

    @property
    def available(self) -> bool:
        return super().available and self.room_regs is not None


class Smart365AirUnitEntity(Smart365Entity):
    """Entity attached to an air unit (ventilation, dehumidifier, air integration)."""

    def __init__(self, coordinator: Smart365Coordinator, unit: int, key: str) -> None:
        super().__init__(coordinator, f"air{unit}_{key}")
        self.unit = unit
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{self._entry_id}_air{unit}")},
            manufacturer=MANUFACTURER,
            model="Unità aria",
            translation_key="air_unit",
            translation_placeholders={"unit": str(unit + 1)},
            via_device_id=coordinator.device_ids.get(self._entry_id),
        )

    async def write_command(self, field: int, value: int) -> None:
        """Write the command register of a feedback field."""
        # shortcut: the write is checked by reading the command register back; if the panel
        # clears it once the unit has acted, every command reports "write_rejected". Then pass
        # verify=False here: the state comes from the feedback register anyway.
        await self.coordinator.async_write(
            air_address(self.unit, field + AIR_COMMAND_SHIFT), value
        )

    @property
    def air_regs(self) -> list[int] | None:
        """Raw registers of this air unit."""
        return self.coordinator.data.air_units.get(self.unit)

    @property
    def available(self) -> bool:
        return super().available and self.air_regs is not None
