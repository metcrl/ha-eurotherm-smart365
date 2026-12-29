# Changelog

[Italiano](CHANGELOG.md) | **English**

## 0.2.7 (29 December 2026)

- A room that does not exist, reading 0 °C, no longer appears when the panel leaves a sensor type in an empty slot of a module. In that case the rooms served by the air units could be wrong too. If you already have such a room, you can delete its device from Home Assistant after updating. Reported by a tester with a real panel.
- A note on 0.2.6: when a room goes to Auto, some panels set the manual temperature to 20 °C by themselves. In that case the previous one is not kept, but neither is the 10 °C used for "off".

## 0.2.6 (29 December 2026)

- When you switch a room that was turned off from Home Assistant back to Auto, the panel also gets back its previous manual temperature. Before, it kept the 10 °C used for "off", and choosing Manual on the panel later made the room go cold.
- If you change the temperature on the panel and turn the room off from Home Assistant right after, the new temperature comes back when you turn the room on again. Before, the old one could come back.
- **Off by** says Home Assistant only for rooms that were really turned off from there. A room set to 10 °C on the panel is shown as turned off by the panel. Rooms turned off from Home Assistant before 0.2.5 are shown as turned off by the panel until you turn them back on.
- Device models are in English (Zone, Room, Air unit) in every language. Names do not change.

## 0.2.5 (29 December 2026)

- When the season changes, the integration only adjusts the rooms turned off from Home Assistant. Before, it adjusted any room in manual at 10 or 35 °C, even if you had chosen that temperature on the panel or in the app.
- The temperature a room had before it was turned off is now kept across Home Assistant restarts, and it is the one that comes back when you turn the room on again. This also applies to rooms that were following the program.
- If that temperature is not known, Home Assistant asks you to set one instead of using 20 °C (25 °C in cooling).
- **If you update with rooms already turned off from Home Assistant**: they stay off, but the first time you turn them back on you have to choose a temperature. If the season changes before then, check them by hand.

## 0.2.4 (22 December 2026)

- If the panel misses a single update (30 seconds), entities keep their last values instead of becoming unavailable. They become unavailable only if the next update fails too. One tester's panel did this about twenty times a week, in the evening and at night.
- Each room thermostat has a new attribute, **Off by**. It tells you whether the room is off because its zone is off, because you turned it off on the panel or because you turned it off from Home Assistant. Use it to tell these cases apart in automations.
- When you turn a room that was turned off from Home Assistant back on in Heat or Cool, it returns to the manual temperature it had before, even if that was chosen on the panel. Before, in that case it went to 20 °C (25 °C in cooling). After a Home Assistant restart, 20 and 25 °C still apply.
- The remembered manual temperature is separate for each season: the 27 °C chosen in summer is no longer suggested in winter.
- If the panel's Modbus port or ID changes, just add the panel again with the new details: the existing entry is updated. Before, only the IP address was updated.
- A mistyped IP address (for example with two dots in a row) gives "cannot connect" instead of an unknown error.
- Reloading the integration during an update can no longer leave a second connection to the panel open.
- Less work for Home Assistant: if no value has changed, entities are not recalculated.

## 0.2.3 (21 December 2026)

- Turning a room **Off** did not work in heating: the integration wrote 5 °C, the panel refused it and kept 10 °C, and Home Assistant showed an error and left the room in manual. "Off" is now 10 °C, the temperature the panel itself uses for rooms that are off. The thermostat accepts 10.5 to 34.5 °C. Reported by a tester with a real panel.
- When a room switches to manual, Home Assistant shows the chosen temperature at once, instead of the old one for about 30 seconds.

## 0.2.2 (21 December 2026)

- With Home Assistant in English, the setup window calls the first field "IP address" instead of "Host", matching the Italian one.
- Shorter and simpler README, with ventilation units and dehumidifiers in the description.
- The repository is no longer a fork of the original integration, so it shows up in GitHub search. The address does not change.

## 0.2.1 (21 December 2026)

- Rooms are called "Module 1 room 1", "Module 2 room 1" and so on, instead of "Room 1", "Room 9" and so on: numbering restarts from 1 in each module, without gaps. Rooms you have already renamed and existing entity IDs do not change.
- The panel device takes the name of the integration entry: with two panels, rename the entries to tell them apart.
- The outlet air temperature of air units shows as unknown when the panel sends 0: units without that probe send 0 instead of the "not available" value.
- Air units: fixed the `served_rooms` list of rooms served. Real panels put all rooms in the second map instead of splitting them between the two maps as the manual suggested. The list now shows the room names used in Home Assistant (for example "Module 2 room 1", or the name you gave it) instead of the panel's running number, which did not match the names.
- Heating and cooling integration offsets: the limit goes from 0.7 to 7 °C. The manual could be read as 0-0.7 °C, but all testers' panels have 7.0 °C in heating, which was out of range before and could not be set again.
- A room turned off on the panel and turned back on from Home Assistant in Heat took as its manual temperature the 10 °C the panel uses for rooms that are off, so in practice it stayed off. It now returns to the manual temperature the panel remembers.
- Corrected the description of "Worst room": it is not the room furthest from comfort. The Modbus manual does not say what it means. On the testers' systems it is on for at most one room per module, often not the coldest one and sometimes a room that is off.

## 0.2.0 (14 December 2026)

This version requires **Home Assistant 2026.11** or later; 0.1.1 worked from 2025.1. It works with any panel software; air units and the other Rev.09 features need panel software **1.14.0** or later.

### What changes for users

- The "Download diagnostics" button on the integration page returns the configuration found and the raw values of the panel's registers, without the IP address and serial number. Use it to report problems.
- Rooms can be turned off from Home Assistant. The panel does not allow a single room to be turned off over Modbus, so `Off` sets the room to manual at 5 °C in heating or 35 °C in cooling. When you turn it back on, the last manual temperature returns; if it is not known, 20 °C in heating and 25 °C in cooling.
- When the season changes, rooms that are off stay off: the temperature goes from 5 °C to 35 °C, or the other way round. This works whether the season is changed from Home Assistant, the panel or the app, even while Home Assistant is stopped.
- If the panel ignores a change, Home Assistant shows an error instead of pretending it worked. Users reported this for turning zones off and for the air boost after the 2024 app update.
- Turning on a room while its zone is off gives an error that explains why, instead of doing nothing.
- After each command the integration reads the panel again at once, so a command sent right after another (turn on the zone, then the room) sees the effect of the first. A command on several rooms together, such as "turn everything off", reads the panel only once for all of them.
- With Home Assistant in another language, devices are called Zone, Room and Air unit instead of Zona, Stanza and Unità aria. Nothing changes in Italian, and the IDs of existing entities stay the same.
- The manual gives two different addresses for zones from the fourth on: the integration tries both and uses the one where the Zone ID register matches. If a zone answers at neither, a notice under Settings → Repairs asks you to send the diagnostics.
- If a zone, module or room does not answer, only that one becomes unavailable. Before, the whole integration stopped.
- Devices for rooms or zones that the panel no longer has can be deleted from Home Assistant.
- If the panel sends an incomplete Modbus reply, the integration reopens the connection and repeats the request. Before, the connection could stay out of step.

### New entities

- Sensor communication error, one per module, with the list of sensors that do not answer.
- Outdoor temperature input, disabled by default: passes an outdoor temperature from Home Assistant to the panel. It writes register 57 and shows register 58, the temperature the panel is using. In beta 0.2.0b2 it wrote to 58 by mistake, which is read-only.
- Rediscover zones and rooms button: reloads the integration after you add rooms or modules.
- High humidity, cooling blocked, for each room with a humidity sensor: explains why a room is not cooling in summer.
- Room mode, for each room: the mode active on the panel, including Party, Early bird, Goodnight and Temporary manual, which can only be set on the panel or in the app. Before, it was only a thermostat attribute.
- Module type, diagnostic: tells you whether the module has a mixing valve.
- Icons for zone mode, season, air boost, and flow and dew point sensors.

### Air units and panel software 1.14

Rev.09 of the manual (1 August 2026, panel software 1.14.0 or later) exposes the air units. At startup the integration checks whether the panel has the new registers; panels with older software work as before.

- One device per air unit (ventilation unit, dehumidifier), up to 8: switches for air renewal, dehumidification, integration and sanification, fan speed selector (1-3), temperatures for water inlet, air outlet, outdoor air and supply air, season, communication error and alarm. The state comes from the unit's feedback register; commands go to the command register. Functions and probes the unit does not have (value 32767) do not create entities.
- For each zone: Suspension switch, dehumidification threshold in cooling (5-90%), heating and cooling integration offsets (0-0.7 °C). Threshold and offsets are enabled only if there is at least one air unit.
- For each module: Energy request, the A13 output that calls the boiler or heat pump.
- For each room: Worst room, diagnostic and disabled by default.
- The zone air renewal boost no longer exists in Rev.09: on 1.14 panels the air unit controls replace it.

### Fixes

- The thermostat accepts temperatures from 5.5 to 34.5 °C. 5 and 35 °C are the temperatures used for "off": if you set them by hand, the room showed as off at the next update.
- A block of registers that does not answer (a zone, an air unit that is switched off) is logged once, not every 30 seconds.
- Rev.09 registers are used only if the zone, module and room ones all answer: panel software that had only some of them no longer makes all rooms unavailable.

### Setup

- The integration has an icon, shown on the integrations page and in the Marketplace.
- The README explains how to install with both the Home Assistant Marketplace (available in 2026.12) and HACS.
- The Port field explains what to check if 502 does not work: one panel on the forum is set to 599.

### Protocol

- The integration follows Rev.06 and Rev.09 (1 August 2026, see above) of the Eurotherm manual *SmartComfort 365 Modbus interface for home automation* (29 August 2023), shared in the [inDomus forum discussion](https://github.com/indomus/forum/discussions/1439). 0.1.1 was written for Rev.05 (21 February 2022).
- Between Rev.05 and Rev.06, all registers used have the same address and meaning. Rev.06 adds a table for each zone and each module, where Rev.05 gave only the offset rule.
- From zone 4 to zone 8, those tables do not follow the 130 offset (480, 510, 640, 770, 900 instead of 490, 620, 750, 880, 1010). Rev.09 also repeats both the tables and the rule. At startup the integration tries the offset first, then the table, and keeps the address where the Zone ID register matches the zone.
- Rev.09 (1 August 2026) confirms the serial number in registers 50 and 51 and states that addresses are zero-based. It sets the maximum to 6 zones and 6 modules and adds the registers described above.

### For developers

- The code uses only Home Assistant 2026.11 APIs: the thermostat's `native_*` properties and `via_device_id` to link devices. The old ones will be removed in 2027.8 and 2027.11.
- Tests use the official `pytest-homeassistant` package, which replaced `pytest-homeassistant-custom-component`. CI runs them with Python 3.14 on the minimum version (2026.11.0) and on the latest.
- Tests fail if Home Assistant reports that the integration uses a deprecated API: HA only writes it to the log, so they used to pass anyway. CI publishes the pytest summary and the HA version as an annotation.
- The diagnostics downloaded from Home Assistant contain the panel's registers, including the Rev.06 zone tables, the air units and the new Rev.09 registers. If the `registers` part is saved to `tests/fixtures/real_panel.json`, the tests run on data from a real panel.
- `tests/test_full_panel.py` simulates a complete panel built from the Rev.09 register map: 6 zones (with both possible addresses), 48 rooms and 8 air unit slots. Like a real panel, it refuses writes to read-only registers and values outside the manual's limits, and its status registers follow the commands.

## 0.1.1

Original version by [pls70](https://github.com/pls70/ha-eurotherm-smart365).
