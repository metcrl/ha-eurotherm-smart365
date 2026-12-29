"""Tests for the Eurotherm Smart365 integration."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.components.climate import HVACMode
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from pytest_homeassistant.common import MockConfigEntry

from custom_components.eurotherm_smart365.const import CONF_UNIT_ID, DOMAIN, MODEL
from custom_components.eurotherm_smart365.modbus import Smart365Client

import asyncio
import json
from pathlib import Path

import pytest

from .fake_device import FakeSmart365, rev09_registers


def entry_data(device: FakeSmart365) -> dict:
    return {CONF_HOST: "127.0.0.1", CONF_PORT: device.port, CONF_UNIT_ID: 1}


async def setup(hass: HomeAssistant, device: FakeSmart365) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title=MODEL, data=entry_data(device), unique_id="65538")  # as the flow names it
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def set_mode(hass: HomeAssistant, hvac_mode: str) -> None:
    """Set the mode of room 1."""
    await hass.services.async_call(
        "climate", "set_hvac_mode",
        {"entity_id": "climate.module_1_room_1", "hvac_mode": hvac_mode}, blocking=True,
    )


async def test_config_flow(hass: HomeAssistant, device: FakeSmart365) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], entry_data(device))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == str((1 << 16) | 2)


async def test_config_flow_cannot_connect(hass: HomeAssistant, device: FakeSmart365) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    data = entry_data(device) | {CONF_PORT: 1}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_setup_discovers_rooms(hass: HomeAssistant, device: FakeSmart365) -> None:
    entry = await setup(hass, device)
    climates = hass.states.async_entity_ids("climate")
    assert len(climates) == 6
    state = hass.states.get("climate.module_1_room_1")
    assert state.state == HVACMode.AUTO
    assert state.attributes["current_temperature"] == 19.0
    assert state.attributes["temperature"] == 20.0
    assert hass.states.get("sensor.smartcomfort_365_outdoor_temperature").state == "12.0"
    assert hass.states.get("select.zone_1_mode").state == "home"
    # Temperature-only sensors: no humidity entities
    assert not [s for s in hass.states.async_entity_ids("sensor") if "humidity" in s]
    registry = er.async_get(hass)
    assert registry.async_get("switch.zone_1_air_renewal_boost").disabled
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    (room,) = [d for d in devices if (DOMAIN, "65538_room0_0") in d.identifiers]
    assert room.name == "Module 1 room 1"  # translated device name
    (panel,) = [d for d in devices if (DOMAIN, "65538") in d.identifiers]
    assert panel.name == MODEL  # the entry title: renaming the entry tells two panels apart
    assert not [key for key in ir.async_get(hass).issues if key[0] == DOMAIN]  # zone 1 answers


async def test_set_temperature(hass: HomeAssistant, device: FakeSmart365) -> None:
    await setup(hass, device)
    await hass.services.async_call(
        "climate", "set_temperature",
        {"entity_id": "climate.module_1_room_2", "temperature": 21.5}, blocking=True,
    )
    assert device.writes == [(1610, 215), (1609, 2)]
    await hass.async_block_till_done()
    assert hass.states.get("climate.module_1_room_2").state == HVACMode.HEAT

    device.writes.clear()
    await hass.services.async_call(
        "climate", "set_hvac_mode",
        {"entity_id": "climate.module_1_room_2", "hvac_mode": "auto"}, blocking=True,
    )
    assert device.writes == [(1609, 1)]


async def test_zone_off_and_season(hass: HomeAssistant, device: FakeSmart365) -> None:
    await setup(hass, device)
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": "select.zone_1_mode", "option": "off"}, blocking=True,
    )
    assert device.writes == [(102, 1)]
    await hass.async_block_till_done()
    assert hass.states.get("climate.module_1_room_1").state == HVACMode.OFF
    # Turning the room on would do nothing while the zone is off: say so
    from homeassistant.exceptions import ServiceValidationError

    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            "climate", "turn_on", {"entity_id": "climate.module_1_room_1"}, blocking=True
        )
    assert err.value.translation_key == "zone_off"
    with pytest.raises(ServiceValidationError):  # the same through set_temperature
        await hass.services.async_call(
            "climate", "set_temperature",
            {"entity_id": "climate.module_1_room_1", "temperature": 21, "hvac_mode": "heat"},
            blocking=True,
        )
    assert device.writes == [(102, 1)]
    # Zone back on, then the room at once: the second command must see the first
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": "select.zone_1_mode", "option": "home"}, blocking=True,
    )
    await hass.services.async_call(
        "climate", "turn_on", {"entity_id": "climate.module_1_room_1"}, blocking=True
    )
    assert device.writes == [(102, 1), (102, 0), (1209, 1)]
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": "select.zone_1_mode", "option": "off"}, blocking=True,
    )

    device.registers[101] = 0
    await hass.config_entries.async_reload(
        hass.config_entries.async_entries(DOMAIN)[0].entry_id
    )
    await hass.async_block_till_done()
    device.registers[102] = 0
    await hass.config_entries.async_entries(DOMAIN)[0].runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("climate.module_1_room_1").attributes["hvac_modes"] == ["auto", "cool", "off"]


async def test_negative_outdoor_temperature(hass: HomeAssistant, device: FakeSmart365) -> None:
    device.registers[58] = 65536 - 35
    await setup(hass, device)
    outdoor = [s for s in hass.states.async_all("sensor") if "outdoor" in s.entity_id]
    assert outdoor and float(outdoor[0].state) == -3.5


def flow_sensors(hass: HomeAssistant, key: str) -> list[str]:
    registry = er.async_get(hass)
    return [e.entity_id for e in registry.entities.values() if e.unique_id.endswith(key)]


async def test_flow_probe_present(hass: HomeAssistant, device: FakeSmart365) -> None:
    await setup(hass, device)
    assert flow_sensors(hass, "module0_flow_temperature")
    assert flow_sensors(hass, "module0_flow_setpoint")


async def test_no_flow_probe(hass: HomeAssistant, device: FakeSmart365) -> None:
    device.registers[1146] = 0
    await setup(hass, device)
    assert not flow_sensors(hass, "module0_flow_temperature")
    assert flow_sensors(hass, "module0_flow_setpoint")


async def test_pseudo_off_and_back(hass: HomeAssistant, device: FakeSmart365) -> None:
    await setup(hass, device)
    await hass.services.async_call(
        "climate", "set_hvac_mode",
        {"entity_id": "climate.module_1_room_1", "hvac_mode": "off"}, blocking=True,
    )
    # Heating season: manual mode at 10 °C, the lowest a real panel accepts (it clamps 5 °C to 10)
    assert device.writes == [(1210, 100), (1209, 2)]
    device.registers[1208] = 100  # in manual mode the panel targets the setback temperature
    await hass.config_entries.async_entries(DOMAIN)[0].runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("climate.module_1_room_1").state == HVACMode.OFF
    assert hass.states.get("climate.module_1_room_1").attributes["off_by"] == "home_assistant"

    device.writes.clear()
    await hass.services.async_call(
        "climate", "set_hvac_mode",
        {"entity_id": "climate.module_1_room_1", "hvac_mode": "heat"}, blocking=True,
    )
    # Back to the 20 °C it had in the program
    assert device.writes == [(1210, 200), (1209, 2)]

    device.writes.clear()
    device.registers[1609] = 0  # room 2 switched off on the panel: real panels then target 10 °C
    device.registers[1608] = 100
    await hass.config_entries.async_entries(DOMAIN)[0].runtime_data.async_refresh()
    assert hass.states.get("climate.module_1_room_2").attributes["off_by"] == "panel"
    await hass.services.async_call(
        "climate", "set_hvac_mode",
        {"entity_id": "climate.module_1_room_2", "hvac_mode": "heat"}, blocking=True,
    )
    assert device.writes == [(1610, 210), (1609, 2)]  # the panel's manual setpoint, not 10 °C
    # Shown at once, though the panel's target in use (x208) still reads 10 °C until it catches up
    assert hass.states.get("climate.module_1_room_2").attributes["temperature"] == 21.0

    device.registers[102] = 1  # zone 1 switched off: its rooms are off because of the zone
    await hass.config_entries.async_entries(DOMAIN)[0].runtime_data.async_refresh()
    assert hass.states.get("climate.module_1_room_2").attributes["off_by"] == "zone"


async def test_ignored_write_raises(hass: HomeAssistant, device: FakeSmart365) -> None:
    device.ignore_writes.add(102)
    await setup(hass, device)
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            "select", "select_option",
            {"entity_id": "select.zone_1_mode", "option": "off"}, blocking=True,
        )
    assert err.value.translation_key == "write_rejected"


async def test_unreadable_room_only_loses_that_room(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    entry = await setup(hass, device)
    for address in range(1200 + 400 * 3, 1200 + 400 * 3 + 11):
        del device.registers[address]
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("climate.module_1_room_4").state == "unavailable"
    assert hass.states.get("climate.module_1_room_1").state == HVACMode.AUTO


async def test_module_comm_errors(hass: HomeAssistant, device: FakeSmart365) -> None:
    device.registers[1143] = 0b101
    await setup(hass, device)
    (entity_id,) = flow_sensors(hass, "module0_comm_error")
    state = hass.states.get(entity_id)
    assert state.state == "on"
    assert state.attributes["failed_sensors"] == [1, 3]


async def test_outdoor_input_and_rediscover(hass: HomeAssistant, device: FakeSmart365) -> None:
    entry = await setup(hass, device)
    registry = er.async_get(hass)
    (number_id,) = flow_sensors(hass, "outdoor_temperature_input")
    assert registry.async_get(number_id).disabled
    (button_id,) = flow_sensors(hass, "rediscover")
    device.registers.update({1142: 7, 3603: 1, 3605: 200})  # a seventh room appears
    await hass.services.async_call("button", "press", {"entity_id": button_id}, blocking=True)
    await hass.async_block_till_done()
    assert len(hass.states.async_entity_ids("climate")) == 7
    assert hass.config_entries.async_get_entry(entry.entry_id).state.name == "LOADED"


async def test_season_change_keeps_off_rooms_off(hass: HomeAssistant, device: FakeSmart365) -> None:
    entry = await setup(hass, device)
    await hass.services.async_call(
        "climate", "set_hvac_mode",
        {"entity_id": "climate.module_1_room_1", "hvac_mode": "off"}, blocking=True,
    )
    device.registers[1208] = 100  # the panel follows the manual temperature
    await entry.runtime_data.async_refresh()
    device.writes.clear()
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": "select.zone_1_season", "option": "cooling"}, blocking=True,
    )
    # Cooling: the OFF temperature becomes 35 °C, not a 10 °C cooling target
    assert device.writes == [(101, 0), (1210, 350)]
    # Shown OFF at once, though the target in use (x208) still reads 10 °C until the next poll
    assert hass.states.get("climate.module_1_room_1").state == HVACMode.OFF


async def test_season_changed_on_panel_keeps_off_rooms_off(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    entry = await setup(hass, device)
    await set_mode(hass, "off")
    device.registers.update({1609: 2, 1610: 100})  # room 2: 10 °C manual chosen on the panel
    await entry.runtime_data.async_refresh()
    device.writes.clear()
    device.registers[101] = 0  # the season is switched from the panel, not from HA
    await entry.runtime_data.async_refresh()
    assert device.writes == [(1210, 350)]  # room 2 is left alone

    # Taken over on the panel, then set there to an OFF temperature: no longer ours to move
    for manual in (240, 350):
        device.registers[1210] = manual
        await entry.runtime_data.async_refresh()
    device.writes.clear()
    device.registers[101] = 1
    await entry.runtime_data.async_refresh()
    assert device.writes == []


async def test_set_temperature_with_off_turns_off(hass: HomeAssistant, device: FakeSmart365) -> None:
    await setup(hass, device)
    await hass.services.async_call(
        "climate", "set_temperature",
        {"entity_id": "climate.module_1_room_1", "temperature": 18, "hvac_mode": "off"}, blocking=True,
    )
    assert device.writes == [(1210, 100), (1209, 2)]


async def test_malformed_frame_reconnects(device: FakeSmart365) -> None:
    client = Smart365Client("127.0.0.1", device.port, 1)
    try:
        assert await client.read_registers(58, 1) == [120]
        device.malformed_next = True
        # The broken answer closes the connection; the retry on a new one succeeds.
        assert await client.read_registers(58, 1) == [120]
        assert await client.read_registers(59, 1) == [1]
    finally:
        await client.close()


async def test_high_humidity_blocks_cooling(hass: HomeAssistant, device: FakeSmart365) -> None:
    device.registers[1203] = 2  # room 1 measures humidity, the others do not
    device.registers[1204] = 16  # high humidity, cooling inhibited
    await setup(hass, device)
    (entity_id,) = flow_sensors(hass, "high_humidity")
    assert entity_id == flow_sensors(hass, "room0_0_high_humidity")[0]
    assert hass.states.get(entity_id).state == "on"
    (condensation,) = flow_sensors(hass, "condensation")
    assert hass.states.get(condensation).state == "off"


async def test_room_mode_sensor(hass: HomeAssistant, device: FakeSmart365) -> None:
    device.registers[1209] = 4  # room 1 in party mode, set from the panel
    device.registers[1209 + 400] = 9  # not in the manual
    await setup(hass, device)
    (party,) = flow_sensors(hass, "room0_0_room_mode")
    (unknown,) = flow_sensors(hass, "room0_1_room_mode")
    (auto,) = flow_sensors(hass, "room0_2_room_mode")
    assert hass.states.get(party).state == "party"
    assert hass.states.get(unknown).state == "unknown"
    assert hass.states.get(auto).state == "auto"
    # The climate entity shows party as its own mode, which is manual-like: not auto
    assert hass.states.get("climate.module_1_room_1").attributes["room_mode"] == "party"


async def test_module_type(hass: HomeAssistant, device: FakeSmart365) -> None:
    await setup(hass, device)
    (entity_id,) = flow_sensors(hass, "module0_type")
    assert hass.states.get(entity_id).state == "mix"
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    device.registers[1144] = 1
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "no_mix"


REAL_PANEL = Path(__file__).parent / "fixtures" / "real_panel.json"


async def test_real_panel_dump(hass: HomeAssistant, socket_enabled) -> None:
    """Addresses checked against a real panel, not against our reading of the manual."""
    registers = {int(a): v for a, v in json.loads(REAL_PANEL.read_text()).items()}
    device = FakeSmart365(registers)
    await device.start()
    try:
        await setup(hass, device)
        rooms = [
            (module, room)
            for module in range(8)
            for room in range(8)
            if registers.get(1203 + 400 * room + 3260 * module, 0) != 0  # sensor type
        ]
        assert len(hass.states.async_entity_ids("climate")) == len(rooms)
        assert not [
            s.entity_id for s in hass.states.async_all() if s.state == "unavailable"
        ]
        # Values read by hand off this dump (a tester's office, 2 modules, 12 rooms, 2 air units)
        served = [
            hass.states.get(flow_sensors(hass, f"air{unit}_communication")[0]).attributes[
                "served_rooms"
            ]
            for unit in (0, 1)
        ]
        assert served[0] == ["Module 2 room 1", "Module 2 room 2", "Module 2 room 4"]
        # the two units split the 12 rooms, as the panel's setup does
        assert sorted(served[0] + served[1]) == sorted(
            f"Module {m} room {r}" for m, n in ((1, 5), (2, 7)) for r in range(1, n + 1)
        )
        offset = hass.states.get(flow_sensors(hass, "zone0_heating_integration_offset")[0])
        assert float(offset.state) == 7.0
        assert not flow_sensors(hass, "module1_flow_temperature")  # direct module: reads 0
    finally:
        await device.stop()


async def test_season_changed_while_ha_was_down(hass: HomeAssistant, device: FakeSmart365) -> None:
    entry = await setup(hass, device)
    device.registers.update({1209: 2, 1210: 225})
    await entry.runtime_data.async_refresh()
    await set_mode(hass, "off")
    await hass.config_entries.async_unload(entry.entry_id)
    device.writes.clear()
    device.registers[101] = 0  # already cooling when HA starts
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert device.writes == [(1210, 350)]

    # No cooling setpoint is known: ask for one instead of guessing
    with pytest.raises(HomeAssistantError) as err:
        await set_mode(hass, "cool")
    assert err.value.translation_key == "no_setpoint"
    assert device.writes == [(1210, 350)]
    # Back in heating, after the restart, the setpoint is the one before OFF
    device.registers[101] = 1
    await entry.runtime_data.async_refresh()
    await set_mode(hass, "heat")
    assert device.registers[1210] == 225


async def test_removing_the_entry_deletes_its_store(
    hass: HomeAssistant, device: FakeSmart365, hass_storage: dict
) -> None:
    entry = await setup(hass, device)
    await set_mode(hass, "off")
    await hass.config_entries.async_unload(entry.entry_id)
    key = f"{DOMAIN}.{entry.entry_id}"
    assert hass_storage[key]["data"] == {"off_rooms": {"0_0": 10.0}, "setpoints": {"0_0": {"heat": 20.0}}}
    await hass.config_entries.async_remove(entry.entry_id)
    assert key not in hass_storage


async def test_zone_count_is_capped(hass: HomeAssistant, device: FakeSmart365) -> None:
    device.registers[59] = 500  # garbage: Rev.06 has at most 8 zones
    for zone in range(1, 8):
        base = 100 + 130 * zone
        device.registers.update({base: zone, base + 1: 1, base + 2: 0, base + 3: 0,
                                 base + 4: 1, base + 5: 0})
    await setup(hass, device)
    assert len([e for e in hass.states.async_entity_ids("select") if e.endswith("_mode")]) == 8


@pytest.mark.parametrize(("temperature", "rooms"), [(0, 6), (195, 7)])
async def test_empty_slot_with_a_sensor_type_is_not_a_room(
    hass: HomeAssistant, device: FakeSmart365, temperature: int, rooms: int
) -> None:
    """Seen on a real panel: a type past the 6 sensors declared, with no measurements."""
    device.registers.update({3603: 2, 3605: temperature})
    await setup(hass, device)
    assert len(hass.states.async_entity_ids("climate")) == rooms


async def test_off_while_the_zone_is_off_keeps_the_manual_setpoint(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    # As a real panel with its zone off: target in use 10 °C, manual temperature kept
    device.registers.update({102: 1, 1208: 100, 1209: 2, 1210: 215})
    entry = await setup(hass, device)
    assert hass.states.get("climate.module_1_room_1").attributes["off_by"] == "zone"
    await set_mode(hass, "off")
    device.registers[102] = 0
    await entry.runtime_data.async_refresh()
    assert hass.states.get("climate.module_1_room_1").attributes["off_by"] == "home_assistant"
    await set_mode(hass, "heat")
    assert device.registers[1210] == 215


async def test_fallback_skips_unreadable_room(hass: HomeAssistant, device: FakeSmart365) -> None:
    for room in range(6):
        device.registers[1203 + 400 * room] = 0  # sensor types not reported
    for address in range(1200 + 400 * 3, 1200 + 400 * 3 + 11):
        del device.registers[address]
    await setup(hass, device)
    assert len(hass.states.async_entity_ids("climate")) == 5


async def test_remove_only_stale_devices(hass: HomeAssistant, device: FakeSmart365) -> None:
    from custom_components.eurotherm_smart365 import async_remove_config_entry_device

    entry = await setup(hass, device)
    registry = dr.async_get(hass)
    live, stale = (
        registry.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, key)})
        for key in ("65538_room0_0", "65538_room0_7")
    )
    assert not await async_remove_config_entry_device(hass, entry, live)
    assert await async_remove_config_entry_device(hass, entry, stale)
    # Not loaded (e.g. panel offline at startup): refuse instead of crashing
    await hass.config_entries.async_unload(entry.entry_id)
    assert not await async_remove_config_entry_device(hass, entry, stale)


async def test_stale_response_is_discarded(device: FakeSmart365) -> None:
    client = Smart365Client("127.0.0.1", device.port, 1)
    try:
        device.stale_next = True
        # The late answer (999) to an older request must not be taken for this one.
        assert await client.read_registers(58, 1) == [120]
    finally:
        await client.close()


async def test_write_error_raises(hass: HomeAssistant, device: FakeSmart365) -> None:
    await setup(hass, device)
    del device.registers[1210]  # the panel answers this write with a Modbus exception
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            "climate", "set_temperature",
            {"entity_id": "climate.module_1_room_1", "temperature": 21}, blocking=True,
        )
    assert err.value.translation_key == "write_failed"


async def test_unreadable_zone_and_module_do_not_stop_setup(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    device.registers[59] = 2  # zone 2 (registers 230..235) does not answer
    for address in range(1140, 1147):
        del device.registers[address]  # nor does module 1
    entry = await setup(hass, device)
    assert entry.state.name == "LOADED"
    assert len(hass.states.async_entity_ids("climate")) == 6
    assert hass.states.get("select.zone_1_mode").state == "home"
    assert hass.states.get("select.zone_2_mode").state == "unavailable"
    issues = ir.async_get(hass)
    issue = issues.async_get_issue(DOMAIN, f"zone_address_{entry.entry_id}")
    assert issue.translation_placeholders == {"zones": "2"}
    await hass.config_entries.async_unload(entry.entry_id)
    assert not issues.async_get_issue(DOMAIN, f"zone_address_{entry.entry_id}")


async def test_no_season_guess_without_zone(hass: HomeAssistant, device: FakeSmart365) -> None:
    entry = await setup(hass, device)
    for address in range(100, 106):
        del device.registers[address]
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            "climate", "set_hvac_mode",
            {"entity_id": "climate.module_1_room_1", "hvac_mode": "off"}, blocking=True,
        )
    assert err.value.translation_key == "zone_unavailable"
    assert device.writes == []


async def test_diagnostics(hass: HomeAssistant, device: FakeSmart365) -> None:
    from custom_components.eurotherm_smart365.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    entry = await setup(hass, device)
    data = await async_get_config_entry_diagnostics(hass, entry)
    assert data["entry"][CONF_HOST] == "**REDACTED**"
    assert len(data["topology"]["rooms"]) == 6
    assert data["registers"]["1145"] == 300  # module 1 flow setpoint
    assert "1200" in data["registers"] and "480" not in data["registers"]
    assert "50" not in data["registers"] and "51" not in data["registers"]  # serial number
    assert data["error"] is None
    json.dumps(data)  # HA serialises it as JSON


@pytest.fixture
async def rev09_device(socket_enabled):
    """A running fake panel on software 1.14+, with one air unit."""
    fake = FakeSmart365(rev09_registers())
    await fake.start()
    yield fake
    await fake.stop()


def state_of(hass: HomeAssistant, key: str):
    (entity_id,) = flow_sensors(hass, key)
    return hass.states.get(entity_id)


async def test_rev09_entities(hass: HomeAssistant, rev09_device: FakeSmart365) -> None:
    entry = await setup(hass, rev09_device)
    assert entry.runtime_data.topology.air_units == [0]  # slot 2 serves no room: not installed
    assert not flow_sensors(hass, "air_boost")  # dropped in Rev.09
    assert state_of(hass, "zone0_suspension").state == "off"
    assert float(state_of(hass, "zone0_heating_integration_offset").state) == 7.0  # tester panels store 70
    assert float(state_of(hass, "zone0_dehumidification_threshold").state) == 60
    assert state_of(hass, "module0_energy_request").state == "on"
    assert er.async_get(hass).async_get(flow_sensors(hass, "room0_0_worst_room")[0]).disabled
    # Air unit: only the functions and probes it has
    assert state_of(hass, "air0_renewal").state == "on"
    assert state_of(hass, "air0_dehumidification").state == "off"
    assert not flow_sensors(hass, "air0_integration")
    assert not flow_sensors(hass, "air0_sanification")
    assert not flow_sensors(hass, "air0_water_inlet_temperature")
    assert state_of(hass, "air0_level").state == "level_2"
    assert float(state_of(hass, "air0_air_outdoor_temperature").state) == -3.0
    assert state_of(hass, "air0_operative_mode").state == "heating"
    communication = state_of(hass, "air0_communication")
    assert communication.state == "off"
    assert communication.attributes["served_rooms"] == ["Module 1 room 1", "Module 1 room 2"]
    alarm = state_of(hass, "air0_alarm")
    assert alarm.state == "on" and alarm.attributes["alarm_1"] == 4


async def test_rev09_commands(hass: HomeAssistant, rev09_device: FakeSmart365) -> None:
    await setup(hass, rev09_device)
    calls = [
        ("switch", "turn_off", "air0_renewal", {}),
        ("select", "select_option", "air0_level", {"option": "level_3"}),
        ("switch", "turn_on", "zone0_suspension", {}),
        ("number", "set_value", "zone0_dehumidification_threshold", {"value": 55}),
        ("number", "set_value", "zone0_heating_integration_offset", {"value": 0.5}),
    ]
    for domain, service, key, data in calls:
        (entity_id,) = flow_sensors(hass, key)
        await hass.services.async_call(
            domain, service, {"entity_id": entity_id, **data}, blocking=True
        )
    # Commands go to the command registers, not to the feedback ones
    assert rev09_device.writes == [(27233, 0), (27237, 3), (111, 1), (109, 55), (107, 5)]


async def test_old_panel_answering_zeros_is_not_rev09(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    device.registers.update({address: 0 for address in range(107, 112)})
    entry = await setup(hass, device)
    assert not entry.runtime_data.topology.rev09
    assert flow_sensors(hass, "zone0_air_boost")
    assert not flow_sensors(hass, "zone0_suspension")
    assert not flow_sensors(hass, "energy_request")


async def test_rev09_needs_the_room_register_too(
    hass: HomeAssistant, rev09_device: FakeSmart365
) -> None:
    del rev09_device.registers[1211]  # zone registers present, room x211 missing
    entry = await setup(hass, rev09_device)
    assert not entry.runtime_data.topology.rev09
    assert not [e for e in hass.states.async_entity_ids("climate")
                if hass.states.get(e).state == "unavailable"]
    assert not flow_sensors(hass, "zone0_suspension")


async def test_setpoint_on_the_off_temperature_is_refused(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    from homeassistant.exceptions import ServiceValidationError

    await setup(hass, device)
    for temperature in (10, 35):  # the emulated OFF of heating and cooling
        with pytest.raises(ServiceValidationError):
            await hass.services.async_call(
                "climate", "set_temperature",
                {"entity_id": "climate.module_1_room_1", "temperature": temperature}, blocking=True,
            )
    assert device.writes == []


async def test_unreadable_block_is_warned_once(
    hass: HomeAssistant, device: FakeSmart365, caplog: pytest.LogCaptureFixture
) -> None:
    entry = await setup(hass, device)
    for address in range(1200 + 400 * 3, 1200 + 400 * 3 + 11):
        del device.registers[address]
    for _ in range(3):
        await entry.runtime_data.async_refresh()
    warnings = [r for r in caplog.records
                if r.levelname == "WARNING" and "not readable" in r.getMessage()]
    assert len(warnings) == 1


async def test_panel_that_hangs_times_out(device: FakeSmart365) -> None:
    from custom_components.eurotherm_smart365.modbus import Smart365Error

    client = Smart365Client("127.0.0.1", device.port, 1, timeout=0.2)
    try:
        device.silent = 1  # no answer: the connection is reopened and the retry answers
        assert await client.read_registers(58, 1) == [120]
        device.silent = 2  # no answer twice: an error, not a poll stuck forever
        with pytest.raises(Smart365Error, match="TimeoutError"):  # named: its message is empty
            await client.read_registers(58, 1)
        assert await client.read_registers(58, 1) == [120]  # and the next poll works
    finally:
        await client.close()


async def test_one_missed_poll_keeps_the_last_data(hass: HomeAssistant, device: FakeSmart365) -> None:
    entry = await setup(hass, device)
    outdoor = device.registers.pop(58)  # every poll starts here: the whole poll fails
    await entry.runtime_data.async_refresh()
    assert hass.states.get("climate.module_1_room_1").state != "unavailable"
    await entry.runtime_data.async_refresh()
    assert hass.states.get("climate.module_1_room_1").state == "unavailable"
    device.registers[58] = outdoor
    await entry.runtime_data.async_refresh()
    assert hass.states.get("climate.module_1_room_1").state != "unavailable"


async def test_group_command_shares_polls(hass: HomeAssistant, device: FakeSmart365) -> None:
    await setup(hass, device)
    device.requests = 0
    await hass.services.async_call("climate", "turn_off", {"entity_id": "all"}, blocking=True)
    assert all(state.state == HVACMode.OFF for state in hass.states.async_all("climate"))
    # 6 rooms x (1 read + 2 writes + 2 read-backs), and polls of 9 reads shared by all of them
    polls = (device.requests - 6 * 5) / 9
    assert polls <= 3, polls


async def test_unload_during_a_poll_leaves_no_connection(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    entry = await setup(hass, device)
    device.delay = 0.02
    coordinator = entry.runtime_data  # kept: dropping it would close the socket by itself
    poll = hass.async_create_task(coordinator.async_refresh())
    await asyncio.sleep(0.05)  # a few requests in
    await hass.config_entries.async_unload(entry.entry_id)
    await poll
    await asyncio.sleep(0.05)
    assert device.connections == 0


async def test_off_and_back_restores_the_panel_setpoint(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    entry = await setup(hass, device)

    device.registers.update({1209: 2, 1210: 225})  # 22.5 °C manual, set on the panel
    await entry.runtime_data.async_refresh()
    await set_mode(hass, "off")
    await set_mode(hass, "off")  # twice: the OFF temperature must not replace the remembered one
    await set_mode(hass, "heat")
    assert device.registers[1210] == 225

    # Each season keeps its own: a summer 27 °C must not become a heating setpoint
    device.registers[101] = 0
    await entry.runtime_data.async_refresh()
    await hass.services.async_call(
        "climate", "set_temperature",
        {"entity_id": "climate.module_1_room_1", "temperature": 27}, blocking=True,
    )
    await set_mode(hass, "off")
    device.registers[101] = 1
    await entry.runtime_data.async_refresh()
    await set_mode(hass, "heat")
    assert device.registers[1210] == 225


async def test_off_then_auto_gives_the_panel_its_setpoint_back(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    entry = await setup(hass, device)
    device.registers.update({1209: 2, 1210: 225})
    await entry.runtime_data.async_refresh()
    device.registers[1210] = 230  # changed on the panel after the last poll
    await set_mode(hass, "off")
    device.writes.clear()
    await set_mode(hass, "auto")
    assert device.writes == [(1210, 230), (1209, 1)]
    assert entry.runtime_data.off_rooms == {}


async def test_off_by_panel_for_an_off_temperature_set_there(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    device.registers.update({1209: 2, 1210: 100})
    await setup(hass, device)
    state = hass.states.get("climate.module_1_room_1")
    assert state.state == HVACMode.OFF and state.attributes["off_by"] == "panel"


async def test_poll_running_during_off_does_not_forget_the_room(
    hass: HomeAssistant, device: FakeSmart365
) -> None:
    coordinator = (await setup(hass, device)).runtime_data
    device.delay = 0.02
    poll = hass.async_create_task(coordinator.async_refresh())
    await asyncio.sleep(0.09)  # 9 reads: it has read room 1 (the third or fourth), not finished
    await set_mode(hass, "off")
    await poll
    assert coordinator.off_rooms == {"0_0": 10.0}
    assert hass.states.get("climate.module_1_room_1").attributes["off_by"] == "home_assistant"


async def test_mistyped_address_is_a_connection_error(
    hass: HomeAssistant, device: FakeSmart365, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def open_connection(host: str, port: int) -> None:
        host.encode("idna")  # what the name lookup does first; tests have no real one

    monkeypatch.setattr(asyncio, "open_connection", open_connection)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    data = entry_data(device) | {CONF_HOST: "192.168..11"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], data)
    assert result["errors"] == {"base": "cannot_connect"}


async def test_new_address_and_port_of_a_known_panel(hass: HomeAssistant, device: FakeSmart365) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="65538", data={CONF_HOST: "10.0.0.9", CONF_PORT: 503, CONF_UNIT_ID: 2}
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], entry_data(device))
    assert result["reason"] == "already_configured"
    await hass.async_block_till_done()
    assert dict(entry.data) == entry_data(device)


async def test_unchanged_poll_updates_no_entity(hass: HomeAssistant, device: FakeSmart365) -> None:
    entry = await setup(hass, device)
    updates = []
    entry.runtime_data.async_add_listener(lambda: updates.append(1))
    await entry.runtime_data.async_refresh()
    assert not updates
    device.registers[1205] += 1
    await entry.runtime_data.async_refresh()
    assert len(updates) == 1
