# <img src="custom_components/eurotherm_smart365/brand/icon.png" width="48" align="absmiddle" alt=""> Eurotherm Smart365 for Home Assistant

[Italiano](https://github.com/metcrl/ha-eurotherm-smart365/blob/main/README.md) | **English**

Brings your Eurotherm SmartComfort 365 system into Home Assistant: underfloor heating and cooling, mechanical ventilation and dehumidifiers. Each room becomes a thermostat you can see and control from Home Assistant. It connects to the panel over your home network, without the cloud and without the app.

## What you need

- **Home Assistant 2026.11** or later (check it under Settings → About).
- The SmartComfort 365 panel with **Modbus TCP enabled** (in the panel's advanced menu), on the same network as Home Assistant.
- For ventilation units and dehumidifiers: panel software **1.14** or later. Everything else works with older software too.

## Installation

1. In Home Assistant, open **Settings → Marketplace** (with HACS: ⋮ menu → **Custom repositories**, type **Integration**) and add this address: `https://github.com/metcrl/ha-eurotherm-smart365`
2. Search for **Eurotherm Smart365**, install it and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Eurotherm Smart365**.
4. Enter the panel's IP address (on the panel: Settings → Network). Leave the rest as it is.

Rooms appear as "Module 1 room 1", "Module 1 room 2" and so on. Compare the temperatures with the Smart365 app and give each room its own name.

**Can't connect?** Check that Modbus is enabled on the panel and that the port is right (usually 502). It is best to give the panel a fixed IP address in your router.

**Already using the original integration by [`pls70`](https://github.com/pls70/ha-eurotherm-smart365)?** Remove it before installing this one: your automations and dashboards will keep working.

## What you get

- **Rooms**: a thermostat (Auto follows the panel's program, Heat/Cool holds the temperature you choose, Off), temperature, humidity, battery, and fault or condensation warnings.
- **Zones**: mode (Home, Away, Off) and season (heating or cooling).
- **Panel and modules**: outdoor temperature, flow water temperature, sensor errors.
- **Ventilation units and dehumidifiers** (software 1.14): switches for air renewal, dehumidification, integration and sanification, plus fan speed, temperatures and alarms.

**Turning a room off**: the panel has no "off" for a single room, so the integration sets the room to manual at 10 °C in heating, as the panel does with rooms that are off, and at 35 °C in cooling. When you turn the room back on, it returns to the temperature it had, even after a Home Assistant restart. If that temperature is not known, you are asked to set one.

After adding rooms or updating the panel, press **Rediscover zones and rooms** on the panel's device page.

## Problems and feedback

Open an [issue](https://github.com/metcrl/ha-eurotherm-smart365/issues/new/choose), in English or Italian, and attach the **diagnostics**: Settings → Devices & services → Eurotherm Smart365 → ⋮ menu → **Download diagnostics**. The file does not contain the panel's IP address or serial number.

Data from systems with **4 or more zones** is especially useful: no real system of that size has been tested yet.

The changes in each version are in the [changelog](CHANGELOG.en.md).

---

Based on the original integration by [`pls70`](https://github.com/pls70/ha-eurotherm-smart365). Uses the latest version of the Modbus protocol published by Eurotherm (Rev.09). This project is not affiliated with Eurotherm.
