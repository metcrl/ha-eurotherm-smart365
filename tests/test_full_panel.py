"""End-to-end runs on a fully built Rev.09 panel simulated from the manual's register map."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er, issue_registry as ir

from custom_components.eurotherm_smart365.const import DOMAIN

import pytest

from .fake_device import AIR_NA, ZONE_TABLE, full_panel
from .test_integration import flow_sensors, setup


@pytest.fixture(params=[True, False], ids=["zones_at_table", "zones_at_offset"])
async def panel(request, socket_enabled):
    """The full panel, with zones 4-6 at either address the manual gives."""
    fake = full_panel(table_zones=request.param)
    fake.table_zones = request.param
    await fake.start()
    yield fake
    await fake.stop()


def state(hass: HomeAssistant, key: str):
    (entity_id,) = flow_sensors(hass, key)
    return hass.states.get(entity_id)


async def call(hass: HomeAssistant, domain: str, service: str, key: str, **data) -> None:
    (entity_id,) = flow_sensors(hass, key)
    await hass.services.async_call(domain, service, {"entity_id": entity_id, **data}, blocking=True)


async def test_full_panel_discovery(hass: HomeAssistant, panel) -> None:
    entry = await setup(hass, panel)
    topology = entry.runtime_data.topology
    expected = ZONE_TABLE if panel.table_zones else [100 + 130 * zone for zone in range(6)]
    assert topology.zone_base == dict(enumerate(expected))
    assert topology.bad_zones == []
    assert not [key for key in ir.async_get(hass).issues if key[0] == DOMAIN]
    assert topology.rev09 and topology.air_units == [0, 2]  # the other slots serve no room
    assert topology.modules == list(range(6))
    assert len(hass.states.async_entity_ids("climate")) == 48
    assert len([e for e in hass.states.async_entity_ids("select") if e.endswith("_mode")]) == 6
    assert not [s.entity_id for s in hass.states.async_all() if s.state == "unavailable"]

    # Air unit 1: every function and probe; air unit 3: renewal and fan speed only
    assert state(hass, "air0_renewal").state == "on"
    assert state(hass, "air0_dehumidification").state == "off"
    assert state(hass, "air0_integration").state == "off"
    assert state(hass, "air0_sanification").state == "off"
    assert float(state(hass, "air0_air_outdoor_temperature").state) == -4.5
    assert float(state(hass, "air0_water_inlet_temperature").state) == 35.0
    assert state(hass, "air0_communication").attributes["served_rooms"] == [f"Module 1 room {n}" for n in (1, 2, 3, 4)]
    assert state(hass, "air0_alarm").state == "off"
    assert flow_sensors(hass, "air2_renewal")
    assert not flow_sensors(hass, "air2_dehumidification")
    probes = ("water_inlet", "air_outlet", "air_outdoor", "air_supply")
    assert not [key for key in probes if flow_sensors(hass, f"air2_{key}_temperature")]
    assert state(hass, "air2_level").state == "level_1"
    assert state(hass, "air2_communication").attributes["served_rooms"] == [
        "Module 1 room 7", "Module 1 room 8", *[f"Module 2 room {n}" for n in (1, 2, 3, 4)]
    ]  # rooms counted module after module

    # Zone 6 (at 640 or 750) reads its own registers
    assert float(state(hass, "zone5_dehumidification_threshold").state) == 65
    assert float(state(hass, "zone5_cooling_integration_offset").state) == 0.2
    assert state(hass, "module5_energy_request").state == "on"
    assert er.async_get(hass).async_get(flow_sensors(hass, "room5_3_worst_room")[0]).disabled


async def test_full_panel_commands(hass: HomeAssistant, panel) -> None:
    entry = await setup(hass, panel)
    zone6 = entry.runtime_data.topology.zone_base[5]

    await call(hass, "switch", "turn_on", "air0_dehumidification")
    await call(hass, "select", "select_option", "air2_level", option="level_3")
    await call(hass, "select", "select_option", "zone5_zone_mode", option="away")
    await call(hass, "switch", "turn_on", "zone3_suspension")
    await call(hass, "number", "set_value", "zone5_heating_integration_offset", value=7)
    await call(hass, "climate", "set_temperature", "room1_0_climate", temperature=22)
    assert panel.writes == [
        (27234, 1), (27377, 3), (zone6 + 2, 2),
        (entry.runtime_data.topology.zone_base[3] + 11, 1), (zone6 + 7, 70),
        (1200 + 3260 + 10, 220), (1200 + 3260 + 9, 2),
    ]
    # The panel's status registers follow: Home Assistant shows them, not what it sent
    assert state(hass, "air0_dehumidification").state == "on"
    assert state(hass, "air2_level").state == "level_3"
    assert state(hass, "zone3_suspension").state == "on"
    assert state(hass, "zone5_zone_mode").state == "away"


async def test_outdoor_input_writes_register_57(hass: HomeAssistant, panel) -> None:
    entry = await setup(hass, panel)
    registry = er.async_get(hass)
    (number_id,) = flow_sensors(hass, "outdoor_temperature_input")
    registry.async_update_entity(number_id, disabled_by=None)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await hass.services.async_call(
        "number", "set_value", {"entity_id": number_id, "value": -2.5}, blocking=True
    )
    assert panel.writes == [(57, 65536 - 25)]  # 58 is read-only on the panel
    assert float(hass.states.get(number_id).state) == -2.5  # read back from 58
    assert float(state(hass, "65538_outdoor_temperature").state) == -2.5  # not the air unit's


async def test_panel_refusals_surface_as_errors(hass: HomeAssistant, panel) -> None:
    entry = await setup(hass, panel)
    coordinator = entry.runtime_data
    for address, value in ((58, 100), (27237, 4)):  # read-only register; level above 3
        with pytest.raises(HomeAssistantError) as err:
            await coordinator.client_write(address, value)
        assert err.value.translation_key == "write_failed"


async def test_air_unit_lost_at_runtime(hass: HomeAssistant, panel) -> None:
    entry = await setup(hass, panel)
    for address in range(27220, 27248):
        del panel.registers[address]  # air unit 1 stops answering
    panel.registers[27360 + 4] = AIR_NA  # air unit 3 reports renewal as not available
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "air0_renewal").state == "unavailable"
    assert state(hass, "air0_air_outdoor_temperature").state == "unavailable"
    assert state(hass, "air2_renewal").state == "unknown"
    assert state(hass, "air2_level").state == "level_1"
    assert hass.states.get("climate.module_1_room_1").state != "unavailable"


async def test_zone_settings_lost_keep_the_zone(hass: HomeAssistant, panel) -> None:
    entry = await setup(hass, panel)
    for address in range(107, 112):
        del panel.registers[address]  # zone 1 Rev.09 block stops answering
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "zone0_suspension").state == "unavailable"
    assert state(hass, "zone0_dehumidification_threshold").state == "unavailable"
    assert state(hass, "zone0_zone_mode").state == "home"
    assert hass.states.get("climate.module_1_room_1").state == "auto"


async def test_outlet_zero_means_no_probe(hass: HomeAssistant, panel) -> None:
    entry = await setup(hass, panel)
    panel.registers[27220 + 10] = 0  # real units without the probe send 0, not 32767
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "air0_air_outlet_temperature").state == "unknown"
