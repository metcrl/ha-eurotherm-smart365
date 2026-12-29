"""Room thermostats for the Eurotherm Smart365 integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    DOMAIN,
    OPERATIVE_COOLING,
    OPERATIVE_HEATING,
    ROOM_HUMIDITY,
    ROOM_MANUAL_TEMP,
    ROOM_MODE,
    ROOM_MODE_AUTO,
    ROOM_MODE_MANUAL,
    ROOM_MODE_NAMES,
    ROOM_MODE_OFF,
    ROOM_TARGET_TEMP,
    ROOM_TEMP,
    SENSOR_TYPE_TEMP_HUMIDITY,
    SETBACK,
    ZONE_MODE,
    ZONE_MODE_OFF,
    ZONE_OPERATIVE_MODE,
    from_temperature,
    room_address,
    to_temperature,
)
from .coordinator import Room, Smart365ConfigEntry, Smart365Coordinator
from .entity import Smart365RoomEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Smart365ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up a thermostat for each room."""
    coordinator = entry.runtime_data
    async_add_entities(Smart365Climate(coordinator, room) for room in coordinator.topology.rooms)


class Smart365Climate(Smart365RoomEntity, ClimateEntity):
    """A room thermostat.

    AUTO follows the panel's weekly program; HEAT/COOL (depending on the
    season set on the zone) is the panel's manual mode. The panel cannot switch
    a single room off over Modbus, so OFF is emulated: manual mode with the
    lowest (heating) or highest (cooling) temperature. The whole zone can be
    turned off for real from its select.
    """

    _attr_name = None
    _attr_translation_key = "room"
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 0.5
    # 10 and 35 °C are the emulated OFF (SETBACK): a user setpoint there would be taken for OFF
    _attr_min_temp = 10.5
    _attr_max_temp = 34.5
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_OFF
        | ClimateEntityFeature.TURN_ON
    )

    def __init__(self, coordinator: Smart365Coordinator, room: Room) -> None:
        super().__init__(coordinator, room, "climate")

    @property
    def _manual_hvac_mode(self) -> HVACMode:
        zone = self.zone_regs
        if zone is not None and zone[ZONE_OPERATIVE_MODE] == OPERATIVE_COOLING:
            return HVACMode.COOL
        return HVACMode.HEAT

    @property
    def _setback(self) -> float:
        """Temperature that emulates OFF for the current season."""
        cooling = self._manual_hvac_mode == HVACMode.COOL
        return SETBACK[OPERATIVE_COOLING if cooling else OPERATIVE_HEATING]

    @property
    def native_current_temperature(self) -> float | None:
        return to_temperature(self.room_regs[ROOM_TEMP])

    @property
    def current_humidity(self) -> float | None:
        if self.room.sensor_type != SENSOR_TYPE_TEMP_HUMIDITY:
            return None
        return self.room_regs[ROOM_HUMIDITY]

    @property
    def native_target_temperature(self) -> float | None:
        # In manual mode the target is the manual temperature: x208 follows it only at the next poll
        if self.room_regs[ROOM_MODE] == ROOM_MODE_MANUAL:
            return to_temperature(self.room_regs[ROOM_MANUAL_TEMP])
        return to_temperature(self.room_regs[ROOM_TARGET_TEMP])

    @property
    def _setpoint(self) -> float | None:
        """Setpoint the room has or, if off, the one the panel keeps; None if that is an OFF one."""
        target = self.native_target_temperature
        if self.hvac_mode == HVACMode.OFF:
            # The target in use is the OFF one (10 °C for a room or zone switched off on the panel)
            target = to_temperature(self.room_regs[ROOM_MANUAL_TEMP])
        return target if self.min_temp <= target <= self.max_temp else None

    @property
    def hvac_mode(self) -> HVACMode:
        mode = self.room_regs[ROOM_MODE]
        zone = self.zone_regs
        if mode == ROOM_MODE_OFF or (zone is not None and zone[ZONE_MODE] == ZONE_MODE_OFF):
            return HVACMode.OFF
        # The manual temperature (x210), as the coordinator checks: the target in use (x208)
        # lags a season change by one poll
        manual = to_temperature(self.room_regs[ROOM_MANUAL_TEMP])
        if mode == ROOM_MODE_MANUAL and manual == self._setback:
            return HVACMode.OFF
        if mode == ROOM_MODE_AUTO:
            return HVACMode.AUTO
        return self._manual_hvac_mode

    @property
    def hvac_modes(self) -> list[HVACMode]:
        return [HVACMode.AUTO, self._manual_hvac_mode, HVACMode.OFF]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        mode = self.room_regs[ROOM_MODE]
        zone = self.zone_regs
        off_by = None  # why the room is off: the climate state alone does not tell
        if zone is not None and zone[ZONE_MODE] == ZONE_MODE_OFF:
            off_by = "zone"
        elif mode == ROOM_MODE_OFF:
            off_by = "panel"
        elif self.hvac_mode == HVACMode.OFF:
            off_by = "home_assistant"
        return {
            "room_mode": ROOM_MODE_NAMES.get(mode, str(mode)),
            "off_by": off_by,
            "module": self.room.module + 1,
            "room_index": self.room.index + 1,
        }

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set a manual temperature, switching the room to manual mode."""
        if (hvac_mode := kwargs.get(ATTR_HVAC_MODE)) in (HVACMode.AUTO, HVACMode.OFF):
            await self.async_set_hvac_mode(hvac_mode)
            return
        if hvac_mode is not None:
            self._check_zone_on()
        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is None:
            return
        await self._async_set_manual(temperature)

    def _check_zone_on(self) -> None:
        """Refuse to turn the room on while its zone is off: it would stay off silently."""
        zone = self.zone_regs
        if zone is not None and zone[ZONE_MODE] == ZONE_MODE_OFF:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="zone_off")

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Switch between the weekly program and manual mode."""
        if hvac_mode != HVACMode.OFF:
            self._check_zone_on()
        if hvac_mode == HVACMode.AUTO:
            await self.coordinator.async_write(
                room_address(self.room.module, self.room.index, ROOM_MODE), ROOM_MODE_AUTO
            )
        elif hvac_mode in (HVACMode.HEAT, HVACMode.COOL):
            before_off = self.coordinator.setpoints.get(self.room.key, {})
            target = self._setpoint or before_off.get(hvac_mode)
            if target is None:
                raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_setpoint")
            await self._async_set_manual(target)
        elif hvac_mode == HVACMode.OFF:
            setback = self._setback
            await self._async_set_manual(setback)
            # Only now: a poll already running when the write began would not see it and forget the room
            self.coordinator.off_rooms[self.room.key] = setback
            self.coordinator.save_rooms()

    async def async_turn_on(self) -> None:
        await self.async_set_hvac_mode(HVACMode.AUTO)

    async def async_turn_off(self) -> None:
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def _async_set_manual(self, temperature: float) -> None:
        if self.zone_regs is None:
            # Without the zone the season is unknown: OFF could mean cooling to 10 °C.
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="zone_unavailable")
        if temperature == self._setback and (setpoint := self._setpoint) is not None:
            # OFF overwrites the setpoint on the panel: keep it to come back to
            season = self.coordinator.setpoints.setdefault(self.room.key, {})
            season[self._manual_hvac_mode.value] = setpoint
            self.coordinator.save_rooms()
        await self.coordinator.client_write(
            room_address(self.room.module, self.room.index, ROOM_MANUAL_TEMP),
            from_temperature(temperature),
        )
        await self.coordinator.async_write(
            room_address(self.room.module, self.room.index, ROOM_MODE), ROOM_MODE_MANUAL
        )
