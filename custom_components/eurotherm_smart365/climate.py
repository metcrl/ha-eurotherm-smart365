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
    ROOM_BLOCK_LEN,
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
    def _zone_off(self) -> bool:
        return self.zone_regs is not None and self.zone_regs[ZONE_MODE] == ZONE_MODE_OFF

    def _setpoint(self, regs: list[int]) -> float | None:
        """Setpoint the room has or, if off, the one the panel keeps; None if that is an OFF one."""
        # With the room or its zone off on the panel, the target in use (x208) is 10 °C
        manual = self._zone_off or regs[ROOM_MODE] in (ROOM_MODE_OFF, ROOM_MODE_MANUAL)
        setpoint = to_temperature(regs[ROOM_MANUAL_TEMP if manual else ROOM_TARGET_TEMP])
        return setpoint if self.min_temp <= setpoint <= self.max_temp else None

    @property
    def hvac_mode(self) -> HVACMode:
        mode = self.room_regs[ROOM_MODE]
        if mode == ROOM_MODE_OFF or self._zone_off:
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
        off_by = None  # why the room is off: the climate state alone does not tell
        if self._zone_off:
            off_by = "zone"
        elif self.hvac_mode == HVACMode.OFF:
            ours = mode == ROOM_MODE_MANUAL and self.room.key in self.coordinator.off_rooms
            off_by = "home_assistant" if ours else "panel"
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
        if self._zone_off:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="zone_off")

    def _check_season_known(self) -> None:
        """Refuse to write a temperature blindly: OFF could mean cooling to 10 °C."""
        if self.zone_regs is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="zone_unavailable")

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Switch between the weekly program and manual mode."""
        if hvac_mode != HVACMode.OFF:
            self._check_zone_on()
        coordinator, key = self.coordinator, self.room.key
        before_off = coordinator.setpoints.get(key, {})
        if hvac_mode == HVACMode.AUTO:
            setpoint = before_off.get(self._manual_hvac_mode)
            if key in coordinator.off_rooms and setpoint is not None:
                # Else the OFF temperature could stay as the manual one. A real panel sets its own
                # (20 °C) when a room goes to AUTO; not known for every software version.
                await coordinator.client_write(
                    room_address(self.room.module, self.room.index, ROOM_MANUAL_TEMP),
                    from_temperature(setpoint),
                )
            await coordinator.async_write(
                room_address(self.room.module, self.room.index, ROOM_MODE), ROOM_MODE_AUTO
            )
        elif hvac_mode in (HVACMode.HEAT, HVACMode.COOL):
            target = self._setpoint(self.room_regs) or before_off.get(hvac_mode)
            if target is None:
                raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_setpoint")
            await self._async_set_manual(target)
        elif hvac_mode == HVACMode.OFF:
            self._check_season_known()
            # OFF overwrites the setpoint on the panel. Read it now: it may have changed since the poll
            regs = await coordinator.client_read(
                room_address(self.room.module, self.room.index), ROOM_BLOCK_LEN
            )
            if (setpoint := self._setpoint(regs)) is not None:
                season = coordinator.setpoints.setdefault(key, {})
                season[self._manual_hvac_mode.value] = setpoint
            coordinator.off_rooms[key] = setback = self._setback
            coordinator.save_rooms()
            coordinator.switching_off.add(key)
            try:
                await self._async_set_manual(setback)
            finally:  # if a write failed, the next poll forgets a room that is not off
                coordinator.switching_off.discard(key)

    async def async_turn_on(self) -> None:
        await self.async_set_hvac_mode(HVACMode.AUTO)

    async def async_turn_off(self) -> None:
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def _async_set_manual(self, temperature: float) -> None:
        self._check_season_known()
        await self.coordinator.client_write(
            room_address(self.room.module, self.room.index, ROOM_MANUAL_TEMP),
            from_temperature(temperature),
        )
        await self.coordinator.async_write(
            room_address(self.room.module, self.room.index, ROOM_MODE), ROOM_MODE_MANUAL
        )
