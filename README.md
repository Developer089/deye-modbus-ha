# Deye Modbus for Home Assistant

**English** · [Česky](#česky) · [Deutsch](README.de.md)

Local Home Assistant integration for **Deye three-phase hybrid inverters** (SUN-\*K-SG04LP3 / SG05LP3 family, including the SUN-12K-SG05LP3), with **experimental** support for single-phase hybrids (SUN-\*K-SG01LP1 / SG03LP1 / SG04LP1 / SG05LP1). It talks Modbus TCP directly to the inverter's WiFi/LAN logger or an RS485-to-TCP gateway — no cloud, no SolarMAN account required. The **Deye SUN-EVSE** EV chargers can be added as a separate device ([experimental](#ev-chargers-sun-evse--experimental)).

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Integration](https://img.shields.io/badge/type-local__polling-brightgreen.svg)](#)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-FFDD00.svg?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/developer089)
[![SolarML pilot](https://img.shields.io/badge/SolarML-join%20the%20pilot-F7B500.svg)](https://solarml.cz/en/pilot?utm_source=github&utm_medium=readme&utm_campaign=deye)

> This is a **custom repository**. It is not (yet) in the default catalog, so you add it by link — see [Installation](#installation).

## Smarter control with SolarML (pilot program)

SolarML is an add-on for Home Assistant that plans and controls your battery, inverter, EV charger and water heating from the PV forecast, your household consumption and electricity prices. For Deye three-phase low-voltage hybrids (SG04LP3 family) it currently talks to the inverter over its own Modbus connection, not through this integration's entities: it plans charging from the grid, holding the battery and selling through the inverter's time-of-use table. Reading is verified on a real inverter; control is still being validated. This integration stays fully usable without SolarML.

We're looking for pilot testers with Deye inverters. **[Join the pilot →](https://solarml.cz/en/pilot?utm_source=github&utm_medium=readme&utm_campaign=deye)**

---

## Features

- 100% **local polling** over Modbus TCP — nothing leaves your network.
- Talks directly to the Deye WiFi/LAN logger (default port **8899**) or to an RS485↔TCP gateway (Elfin EW11, USR, etc. — usually port **502**).
- Guided **config flow**: pick your inverter model from a dropdown, then enter host, port, Modbus unit ID and scan interval. No YAML editing needed.
- Rich set of **sensors**: PV strings, battery, grid import/export, per-phase grid/inverter/load, temperatures, plus daily and lifetime energy counters (ready for the HA Energy dashboard).
- Writable **controls** as native HA entities: work mode, solar sell, grid/generator charge, battery current & SOC limits, max sell power, and full 6-slot time-of-use programming.
- Driven by a human-readable **YAML register map** — adding a model is just a new map file, no code changes.
- **Options flow** to tune scan interval, transport, address offset and serial parameters at any time.
- Low-level **services** for advanced/manual register access.
- `pymodbus` is pulled in automatically by Home Assistant via the manifest.

---

## Installation

### Home Assistant 2026.11 and newer — Marketplace (recommended)

Home Assistant 2026.11 replaced HACS with the built-in **Marketplace**; HACS can no longer be installed there.

1. Go to **Settings ▸ Marketplace** (administrators only; accept the warning on the first visit).
2. Select **Add from link** in the upper-right corner. Adding a custom repository needs a connected GitHub account — the Marketplace asks for it if it is missing.
3. Under **GitHub link** enter `https://github.com/Developer089/deye-modbus-ha` and select **Add**. If it asks for a **Type**, choose **Integration**.
4. Open the repository page and select **Install**.
5. **Restart Home Assistant.**
6. Go to **Settings ▸ Devices & Services ▸ Add Integration** and search for **Deye Modbus**.

If you installed this integration with HACS before upgrading, it is migrated automatically and keeps receiving updates under **Settings ▸ Updates**.

### Home Assistant before 2026.11 — HACS

1. In Home Assistant go to **HACS**.
2. Open the top-right menu **⋮ → Custom repositories**.
3. Add the repository URL `https://github.com/Developer089/deye-modbus-ha` and choose category **Integration**.
4. Find **Deye Modbus (Hybrid Inverter)** in the list and click **Download / Install**.
5. **Restart Home Assistant.**
6. Go to **Settings ▸ Devices & Services ▸ Add Integration** and search for **Deye Modbus**.

### Manual installation

1. Copy the folder `custom_components/deye_modbus` from this repository into your Home Assistant `/config/custom_components/` directory, so you end up with `/config/custom_components/deye_modbus/`.
2. **Restart Home Assistant.**
3. Add the integration via **Settings ▸ Devices & Services ▸ Add Integration → "Deye Modbus"**.

---

## Configuration

When you add the integration you get a single setup form:

| Field | Default | Notes |
|-------|---------|-------|
| **Inverter model** | SUN-12K-SG05LP3 | Dropdown; selects the bundled register map. |
| **Host / IP** | — | IP address of the inverter's logger or your RS485↔TCP gateway, e.g. `192.168.x.x`. |
| **Port** | `8899` | See the port guidance below. |
| **Transport** | `tcp` | `solarman_v5` for loggers that speak the Solarman V5 protocol, see below. |
| **Modbus unit ID** | `1` | The Modbus slave/device address. Leave at `1` unless you changed it on a gateway. |
| **Scan interval (s)** | `15` | How often to poll, range **5–300** seconds. |

### Which port?

- **`8899`** — the Deye/SolarMAN **WiFi or LAN stick logger** exposes Modbus TCP on this port. This is the right choice for most people plugging into the inverter's own logger.
- **`502`** — a third-party **RS485-to-TCP gateway** (Elfin EW11, USR, etc.) wired to the inverter's Modbus/BMS RS485 port. These typically speak standard Modbus TCP on 502.

If you are unsure, try `8899` first; if no data appears, try `502`.

### Loggers with the Solarman V5 protocol

Some loggers do not speak Modbus TCP on port 8899 but the **Solarman V5** protocol. The log then shows `Invalid Modbus protocol id` and received data starting with `0xa5`. For these, set the **Transport** to `solarman_v5` and enter the **logger's serial number** (on the logger's web page and usually on its label). For an inverter you have already added, do it under **Configure**.

This transport is **experimental and read-only** for inverters: you get the sensors, but no controls and no write actions. For control, use an RS485↔TCP gateway.

### Finding the inverter's IP

Look in your router's DHCP client list for the logger (often named `Solarman*` / `IGEN*` / the stick's serial), or use the SolarMAN app / a network scanner. Assigning it a static DHCP lease is recommended so the address never changes.

---

## Supported models

### Three-phase hybrids (LP3)

All of these share the three-phase low-voltage hybrid protocol (device type `0x0500`) and the same register map:

| Model key | Label | Max battery current |
|-----------|-------|---------------------|
| `sun5k_sg05lp3` | Deye SUN-5K-SG05LP3 (3-phase hybrid) | 120 A |
| `sun6k_sg05lp3` | Deye SUN-6K-SG05LP3 (3-phase hybrid) | 135 A |
| `sun8k_sg05lp3` | Deye SUN-8K-SG05LP3 (3-phase hybrid) | 190 A |
| `sun10k_sg05lp3` | Deye SUN-10K-SG05LP3 (3-phase hybrid) | 210 A |
| `sun12k_sg05lp3` | Deye SUN-12K-SG05LP3 (3-phase hybrid) — default | 240 A |
| `sun15k_sg05lp3` | Deye SUN-15K-SG05LP3 (3-phase hybrid) | 280 A |
| `sun_sg05lp3_3ph` | Deye SUN-5/6/8/10/12K-SG05LP3 (3-phase hybrid, generic) | 240 A |
| `sun_sg04lp3_3ph` | Deye SUN-5/6/8/10/12K-SG04LP3 (3-phase hybrid) | 240 A |

All three-phase models use the same register map. The model only sets the upper limit of a few number controls, taken from the Deye SG05LP3-EU-SM2 datasheets: the battery charge / discharge, grid charge and generator charge currents, and for the 15K higher power ceilings (*Max Solar Power* up to 24000 W, the other power settings up to 18000 W; the other models keep 16000 W). The inverter enforces its own limits as well.

You can change the model later under **Settings ▸ Devices & services ▸ Deye Modbus ▸ Configure**. Entity IDs do not change. If you set up a 15K with the 12K profile, switch it to the 15K there. Do not switch between a three-phase and a single-phase model: they read different registers.

Rebadged units on the same platform (Sunsynk, etc.) will generally work too.

### Single-phase hybrids (LP1) — experimental, feedback welcome

> ⚠️ **Experimental.** The single-phase map has not been tested on a real inverter by the maintainer yet. Please report what works and what does not in the [issue tracker](https://github.com/Developer089/deye-modbus-ha/issues) — a screenshot of the inverter's own screen next to the Home Assistant values helps a lot.

| Model key | Label |
|-----------|-------|
| `sun_sg05lp1_1ph` | Deye SUN-xK-SG05LP1 (1-phase hybrid, experimental) |
| `sun_sg04lp1_1ph` | Deye SUN-xK-SG04LP1 (1-phase hybrid, experimental) |
| `sun_sg03lp1_1ph` | Deye SUN-xK-SG03LP1 (1-phase hybrid, experimental) |
| `sun_sg01lp1_1ph` | Deye SUN-xK-SG01LP1 (1-phase hybrid, experimental) |

Single-phase Deye hybrids (device type `0x0003`) use a **different register layout** from the three-phase ones, so they get their own map, `maps/sun_1ph_hybrid.yaml`:

- **Sensors** (enabled): PV1/PV2, battery SOC / voltage / current / power / temperature, grid voltage / frequency / power, inverter power, load power, DC and AC temperatures, daily and lifetime energy counters for the Energy dashboard. PV3/PV4, grid CT / current, inverter detail, generator power and environment temperature are available but disabled by default.
- **Controls**: work mode, energy pattern, solar sell, max sell / max solar power, zero export power, battery currents, SOC and voltage limits, grid charging, and time of use (master switch, weekdays, 6 slots with time / end / power / voltage / SOC / charge source). Same names as on the three-phase map, but different registers (e.g. TOU slots live in 250–279 instead of 148–177). The four LP1 choices cover whole families, so they keep the map's own limits (battery currents up to 240 A, powers up to 16000 W); the inverter enforces its own rating.
- **Every control is disabled by default.** Enable only the ones you need, and compare their value with the inverter's screen before changing anything.

The register layout comes from public sources: Deye's Modbus protocol for single-phase hybrids (V118, as referenced by [ha-solarman](https://github.com/davidrapan/ha-solarman)), the single-phase definitions of [kellerza/sunsynk](https://github.com/kellerza/sunsynk), and a community fork of this integration that already reads LP1 inverters.

### EV chargers (SUN-EVSE) — experimental

| Model key | Label |
|-----------|-------|
| `sun_evse11k01` | Deye SUN-EVSE11K01 (EV charger, experimental) |
| `sun_evse22k01` | Deye SUN-EVSE22K01 (EV charger, experimental) |

The charger is a **device of its own**: add the integration a second time and pick the charger model. It is read through the charger's own WiFi logger, not through the inverter.

1. Connect the charger to your WiFi. Reading works in both of its communication modes, WiFi and LoRa.
2. Enter the charger's IP address and port `8899`. The *Modbus unit ID* field is ignored; the integration finds the right one (162 or 3).
3. In the next step enter the **logger serial number**, shown under device information on the logger's web page (open the charger's IP address in a browser).

You get the charging state, power, current and voltage per phase, total power, the power limit, energy today and in total (the total in whole kWh), communication mode and rated power. Charging start mode, fault code, relay temperatures and grid voltage L2/L3 are disabled by default.

**By default the charger is only read.** Deye has not published a Modbus specification for the chargers. The registers (`maps/sun_evse.yaml`) were reverse engineered by the community and confirmed on several 11K01 and 22K01 units with the **EU-AC** suffix: [ha-solarman #1073](https://github.com/davidrapan/ha-solarman/pull/1073), [evcc](https://github.com/evcc-io/evcc/pull/34202) and [deye-solarman-evse-local](https://github.com/bobantonbob/deye-solarman-evse-local). The **EU-EC** variant has not been confirmed yet. The maintainer has not tested the map on a real charger, so please [report](https://github.com/Developer089/deye-modbus-ha/issues/8) what works.

#### Experimental control — at your own risk

> ⚠️ **EXPERIMENTAL, AT YOUR OWN RISK.** Control is based on registers found by the community, not on a Deye specification. **The author has not verified it on a real charger and accepts no liability** for damage to the charger, the vehicle or the installation. The current you set must suit your cable, circuit breaker and vehicle. Do not use it as a safety shut-off.

It takes two deliberate steps:

1. **Settings ▸ Devices & services ▸ Deye Modbus ▸ Configure** on the charger entry: turn on **Enable experimental control** (off by default). For a SUN-EVSE22K01 also set the number of phases it is connected to (3 or 1).
2. Enable the entities you want; both are disabled by default:
   - **Charging Allowed (Experimental)** — switch, stops and starts charging.
   - **Charging Current Limit (Experimental)** — 6–16 A for the 11K01, 6–32 A for the 22K01. While charging is stopped, the value is only remembered for the next start.

What to know:

- Only register 18 is ever written: the power limit in watts, `0` = stop. It is the one control all three community sources agree on. There is no register for the current, so amperes are converted at 230 V per phase; the real current differs slightly with the grid voltage.
- It works only in the charger's **WiFi** mode. In LoRa mode the inverter sets the limit, so commands are refused.
- Each command writes at most once and is then read back. If the charger does not confirm it, you get an error; the write is not repeated. Polling never writes.
- After a restart of Home Assistant with charging stopped, the next start uses 6 A unless you set another current first.
- Known from the community: while stopped, the charger may not notice a newly connected vehicle, and some vehicles report an error when charging is stopped this way.
- Turning the option off removes both entities. It does not change the charger: a limit you set stays until something else changes it.

---

## Entities overview

### Sensors (selection)

| Area | Entities |
|------|----------|
| Status | Run State, Grid Connection (three-phase: grid relay closed or open) |
| PV | PV1/PV2 voltage, current, power (PV3/PV4 available, disabled by default) |
| Battery | SOC, voltage, current, power, temperature (corrected capacity disabled by default) |
| Battery BMS | Charge/discharge current limits, charge/discharge voltages, SOC and temperature reported by a lithium battery's BMS, registers 210–217 (disabled by default) |
| Grid / CT | Grid voltage L1–L3, frequency, per-phase power, total grid power (import +, export −) |
| Inverter | Inverter total power (per-phase voltages, frequency disabled by default) |
| Load | Total load power (per-phase load power/voltage disabled by default) |
| Backup / Generator | Backup power, generator voltage/power (disabled by default) |
| Temperatures | AC (radiator) temperature, DC temperature |
| Energy — today | PV production, battery charge/discharge, grid import/export, load consumption |
| Energy — total | PV production, battery charge/discharge, grid import/export, load consumption (32-bit lifetime counters) |

### Controls

| Type | Entities |
|------|----------|
| Switch | Inverter On/Off, Solar Sell (Export), Grid Charge Enable, Generator Charge Enable, Grid Charge Signal, Generator Charge Signal, Generator Force, Grid / Generator Peak Shaving, Micro Inverter Export Cutoff, On Grid Always On |
| Select | Work Mode (Selling First / Zero Export To Load / Zero Export To CT), Energy Pattern (Battery First / Load First), Generator Port Mode (Generator / Smart Load / Micro Inv Input) |
| Number | Max Sell Power (register 143), Max Solar Power (register 340), Active Power Regulation, Battery Max Charge/Discharge Current, Grid Charge Current, Battery Shutdown/Restart/Low SOC, Battery Capacity, Grid Voltage High/Low limits |
| Number (battery) | Equalization / Absorption / Float / Empty / Shutdown / Restart / Low voltage, Equalization cycle and time, Temperature compensation, Resistance, Charge efficiency |
| Number (charging) | Grid Charge Start Voltage / SOC, Generator Charge Start Voltage / SOC, Generator Charge Current, Generator Max Run Time / Cooling Time / Min Solar Power |
| Number (other) | Zero Export Power, Smart Load On / Off Voltage and SOC, Grid / Generator Peak Shaving Power, Grid Reconnect Time, Grid Frequency High/Low limits, AC Couple Frequency High |
| Time-of-use | Master switch + weekday switches, and 6 slots × Time / End / Power / Voltage / SOC / Charge Source (Off / Grid / Generator / Grid+Generator) / Sell |
| Remote control (three-phase, disabled by default) | Remote Mode, Remote Mode Watchdog Time, Remote Power / Battery / AC Power Control Mode, Remote Battery Power, Remote Battery SOC, Remote Output Power (registers 1100–1111, protocol V105.4) — see [Remote control](#remote-control-registers-11001111) |

### Time of use (TOU)

The entities mirror the *Time of Use* table on the inverter screen:

- **Time Of Use** switches the whole schedule on or off; **TOU Day 1 Monday … TOU Day 7 Sunday** select the days it runs (all eight live in register 146).
- **TOU N Time** is when slot N starts. A slot lasts until the next slot's time; slot 6 wraps around to slot 1. Times are rounded down to 5 minutes, like on the inverter.
- **TOU N End** is when slot N ends. The inverter has no end-time setting, so this is the **same register as TOU N+1 Time**: setting *TOU 1 End* to 06:00 moves the start of slot 2 to 06:00 (and *TOU 6 End* moves the start of slot 1). Use whichever of the two you find easier; they always show the same time.
- **TOU N Power** is the battery power limit (W) during the slot.
- **TOU N Voltage** / **TOU N SOC** is the level the battery is held at in the slot: it is discharged down to it, and charged up to it when a charge source is allowed. The inverter uses **only one of the two** — the read-only **Battery Control Mode** sensor tells you which (`Voltage` → TOU N Voltage, `Capacity (SOC)` → TOU N SOC). Batteries without BMS communication normally run in voltage mode.
- **TOU N Charge Source** allows charging from the grid and/or generator in the slot.
- **TOU N Sell** (three-phase only) is the slot's *Sell* option on the inverter. Tested on a SUN-12K-SG05LP3; other models and older firmware may not have it.

**Gaps between slots.** The six slots always cover the whole day, so a "break" is a slot of its own. To make slot N do nothing special, set *TOU N Charge Source* to `Off` and *TOU N SOC* (or *TOU N Voltage*) to your *Battery Low SOC* level: the battery then behaves as it would without time of use.

There are no separate charge / discharge power registers on these inverters: charging is capped by *Battery Max Charge Current* and *Grid Charge Current*, discharging by *TOU N Power* and *Battery Max Discharge Current*.

### Remote control (registers 1100–1111)

For driving a three-phase inverter from an external controller, protocol V105.4. Remote mode **overrides work mode and time of use** with the setpoints you write, so all eight entities are **disabled by default**. The registers are only polled while at least one of the entities is enabled.

Write the registers in this order:

1. **Remote Mode** (register 1100) — select a mode to switch remote control on.
2. **Remote Mode Watchdog Time** (register 1101, 10–18000 s) — write it right after that; the watchdog then counts down. Keep writing it from your automation. It is the safety net for when Home Assistant stops writing, so do not leave remote mode on without it.
3. Set the control modes (1104–1106) and setpoints. Choose whether *Remote Battery Power* (1109) and *Remote Output Power* (1111) are shown in % or W in the integration options. The default is %, where 90 % is written as 900. W is converted using the rated power of the selected model; for the generic models, enter the rated power in the options. The register has steps of 0.1 % of the rated power (12 W on a 12K), so the value read back can differ slightly from the one you set. The option *Watt values between two register steps* decides what happens to a value in between: round to the nearest step (default), round down (towards 0), or reject it with an error. Switching the unit changes what your automations write: adjust them at the same time. *Remote Battery SOC* (1110) always remains in %.

To hand control back to the inverter, set **Remote Mode** to `Off`.

Tested by the contributor, [@mk-devs](https://github.com/mk-devs), on a SUN-12K-SG05LP3-EU-SM2 with firmware MAIN 2107-1175-1809 and HMI 1001-C05F. Other models and older firmware may not have these registers.

> **Disabled-by-default entities.** To keep the device tidy, some entities ship disabled: PV3/PV4, per-phase inverter/load detail, generator/backup, grid protection limits and a few rarely changed battery parameters. Enable any of them under the device's **Entities** list → open the entity → **Settings** → toggle *Enabled*.

---

## Options

Open the integration and click **Configure** to change (no restart needed — the entry reloads):

- **Scan interval** — 5–300 s.
- **Remote power setpoint unit**, **Watt values between two register steps** and **Rated inverter power** — three-phase models only, see [Remote control](#remote-control-registers-11001111).
- **Transport** — `tcp` (standard Modbus TCP), `rtutcp` (RTU frame over a raw TCP socket, for some gateways) or `solarman_v5` (read-only, see [Loggers with the Solarman V5 protocol](#loggers-with-the-solarman-v5-protocol)).
- **Logger serial number** — only for `solarman_v5`.
- **Address offset** — added to every register address, for gateways that shift the map.
- **Serial parameters** — baud rate, byte size, parity (N/E/O), stop bits (only relevant for `rtutcp`).
- **Write mode** — Modbus function code used when a control entity (number / select / switch) writes a single register:
  - `fc16` *(default)* — "Write Multiple Registers" with one value. This is what Deye's protocol document specifies, and many Deye inverters/loggers **silently ignore FC06**, which shows up as `No response received after 3 retries` and a value that never changes.
  - `fc06` — "Write Single Register" (behaviour of v0.1.1 and earlier). Only use this if your gateway does not support FC16.

---

## Services

For advanced/manual register access. Addresses are decimal and given **before** any configured address offset. Users need administrator rights to call these services.

Every call needs `config_entry_id`, the inverter to write to. To find it, pick the inverter under **Developer tools ▸ Actions** and switch to YAML mode.

| Service | Purpose | Key fields |
|---------|---------|-----------|
| `deye_modbus.write_register` | Write one holding register (uses the *Write mode* option, FC16 by default). | `config_entry_id`, `address`, `value` (0–65535) |
| `deye_modbus.write_registers` | Write a list of 16-bit values starting at an address (FC16). | `config_entry_id`, `address`, `values` (list of 1–123 values, each 0–65535) |
| `deye_modbus.write_u32` | Write a 32-bit value across two registers (FC16). | `config_entry_id`, `address`, `value` (0–4294967295), `word_order` (`high_low` default / `low_high`) |

Example:

```yaml
service: deye_modbus.write_register
data:
  config_entry_id: YOUR_CONFIG_ENTRY_ID
  address: 145      # Solar Sell enable
  value: 1
```

---

## How it works / Modbus notes

- **Everything is read with function code `0x03` (FC03, read holding registers)** — on this inverter both the live measurements and the writable settings live in the holding-register space. Writes use FC16 ("write multiple registers") — Deye ignores FC06.
- **32-bit energy counters are stored low-word-first** (`word_order: low_high`, little-endian by word). The integration reassembles them automatically.
- **Temperatures** use a raw offset of 1000 and scale 0.1, i.e. `°C = (raw − 1000) × 0.1`.
- **Signed values** (battery/grid/load power and current) are decoded as two's-complement. Grid total power is **positive when importing, negative when exporting**.
- The register map is a plain YAML file (`custom_components/deye_modbus/maps/sun_3ph_hybrid.yaml`) derived from Deye's official three-phase energy-storage Modbus protocol document.

---

## Troubleshooting

- **No data / entities unavailable.** Double-check the **port** (`8899` for the Deye logger vs `502` for an RS485↔TCP gateway) and the **Modbus unit ID** (usually `1`). Confirm the IP is reachable from the HA host (`ping`), and that the logger firmware is recent.
- **Only one Modbus master at a time.** The inverter/logger accepts a **single** Modbus connection. This integration will **conflict with the SolarMAN cloud logging and with any other Modbus poller** (a second HA integration, Node-RED, etc.). If the SolarMAN app / cloud is actively connected you may see dropouts — expect to give up cloud logging, or poll via a separate RS485 gateway.
- **Setting a control has no effect / write timeouts.** Make sure *Write mode* in Options is `fc16`. Failed writes are logged by `custom_components.deye_modbus.coordinator` and shown as an error in the UI.
- **Intermittent timeouts.** Increase the **scan interval**, reduce competing connections, or improve WiFi signal to the logger. For flaky gateways try the `rtutcp` transport in Options.
- **`Invalid Modbus protocol id` in the log, with received data starting with `0xa5`.** The logger speaks the Solarman V5 protocol on this port instead of plain Modbus TCP. Set the transport to `solarman_v5`, see [Loggers with the Solarman V5 protocol](#loggers-with-the-solarman-v5-protocol).
- **Wrong or shifted values.** If a gateway shifts the address map, set an **address offset** in Options.

---

## Disclaimer

The control and service entities **write settings to your inverter**. Changing work mode, sell/charge behaviour, SOC and current limits, grid protection windows or time-of-use programming **can affect how your inverter operates**, including battery health and grid interaction. Use these features at your own risk; the authors accept no liability for any damage or loss. If in doubt, leave the write entities disabled and use the integration for monitoring only. This project is not affiliated with or endorsed by Deye.

---

## Support

This integration is free and open source. If it saves you time, you can [buy me a coffee](https://buymeacoffee.com/developer089) — entirely optional.

## Credits

- Architecture modeled on a **Growatt Modbus** Home Assistant integration (coordinator + YAML-driven register map pattern).
- Register map derived from **Deye's official Modbus protocol documentation** for the three-phase energy-storage (hybrid) inverters.
- Single-phase map cross-checked against [kellerza/sunsynk](https://github.com/kellerza/sunsynk), [ha-solarman](https://github.com/davidrapan/ha-solarman) and a community fork of this integration.
- Remote control registers contributed by [@mk-devs](https://github.com/mk-devs).
- EV charger registers from the community work in [ha-solarman #1073](https://github.com/davidrapan/ha-solarman/pull/1073), [evcc](https://github.com/evcc-io/evcc/pull/34202) and [deye-solarman-evse-local](https://github.com/bobantonbob/deye-solarman-evse-local).
- Built on [`pymodbus`](https://github.com/pymodbus-dev/pymodbus).

---

## Česky

[English](#deye-modbus-for-home-assistant) · **Česky** · [Deutsch](README.de.md)

**Deye Modbus pro Home Assistant** je lokální integrace pro **třífázové hybridní měniče Deye** (řada SUN-\*K-SG04LP3 / SG05LP3, včetně SUN-12K-SG05LP3), **experimentálně** i pro jednofázové hybridy (SUN-\*K-SG01LP1 / SG03LP1 / SG04LP1 / SG05LP1). Komunikuje přímo přes Modbus TCP s WiFi/LAN loggerem měniče (výchozí port **8899**) nebo s převodníkem RS485↔TCP (obvykle port **502**). Nepotřebuje cloud ani účet SolarMAN — vše probíhá ve vaší síti.

### Instalace přes Marketplace (Home Assistant 2026.11 a novější)

Od verze 2026.11 nahradil HACS vestavěný **Marketplace**; HACS už nainstalovat nejde.

1. Otevřete **Nastavení ▸ Marketplace** (jen pro administrátory; při první návštěvě potvrďte upozornění).
2. Vpravo nahoře zvolte **Add from link**. Je k tomu potřeba propojený účet GitHub — Marketplace si o něj řekne.
3. Do pole **GitHub link** zadejte `https://github.com/Developer089/deye-modbus-ha` a potvrďte **Add**. Pokud se zeptá na **Type**, zvolte **Integration**.
4. Otevřete stránku repozitáře a zvolte **Install**.
5. **Restartujte Home Assistant** a přidejte integraci **Deye Modbus** v **Nastavení ▸ Zařízení a služby**.

Integrace nainstalovaná dříve přes HACS se po aktualizaci převede sama a dál dostává aktualizace v **Nastavení ▸ Aktualizace**.

### Instalace přes HACS (Home Assistant starší než 2026.11)

1. V **HACS** otevřete menu **⋮ → Custom repositories** (Vlastní repozitáře).
2. Přidejte adresu `https://github.com/Developer089/deye-modbus-ha` a jako kategorii zvolte **Integration**.
3. Najděte **Deye Modbus (Hybrid Inverter)** a nainstalujte.
4. **Restartujte Home Assistant.**
5. Přejděte do **Nastavení ▸ Zařízení a služby ▸ Přidat integraci** a vyhledejte **Deye Modbus**.

Ruční instalace: zkopírujte složku `custom_components/deye_modbus` do `/config/custom_components/` a Home Assistant restartujte.

### Konfigurace

Ve formuláři při přidání integrace zadáte:

- **Model měniče** — výběr z rozbalovacího seznamu (určuje mapu registrů).
- **Host / IP** — adresa loggeru nebo převodníku, např. `192.168.x.x`.
- **Port** — `8899` pro WiFi/LAN logger Deye, `502` pro převodník RS485↔TCP. Pokud si nejste jistí, zkuste nejdřív `8899`.
- **Modbus unit ID** — obvykle `1`.
- **Interval dotazování** — `15` s (rozsah 5–300 s).

IP adresu měniče najdete v seznamu klientů DHCP na routeru; doporučuje se nastavit statickou (rezervovanou) adresu.

### Entity a ovládání

Integrace zpřístupní senzory (FV panely, baterie, síť import/export, zátěž, teploty, denní i celková energie) a ovládací prvky (režim práce, prodej do sítě, nabíjení ze sítě/generátoru, Energy Pattern, limity proudu a SOC baterie, napětí baterie, start nabíjení ze sítě a z generátoru, Smart Load, peak shaving, maximální prodejní výkon, programování podle času – TOU). Některé entity jsou ve výchozím stavu **vypnuté** (PV3/PV4, detaily po fázích) — zapnete je v nastavení dané entity.

**TOU (Time of Use):** přepínač **Time Of Use** zapíná celý plán, **TOU Day 1 Monday … TOU Day 7 Sunday** vybírají dny. Každý ze 6 slotů má začátek (**TOU N Time**), konec (**TOU N End**), limit výkonu baterie (**TOU N Power**), cílovou úroveň baterie (**TOU N Voltage** nebo **TOU N SOC**) a povolený zdroj nabíjení (**TOU N Charge Source**). Třífázové měniče mají navíc volbu *Sell* pro každý slot (**TOU N Sell**), vyzkoušenou na SUN-12K-SG05LP3; jiné modely a starší firmware ji mít nemusí. Měnič používá jen jednu z cílových hodnot — kterou, ukazuje senzor **Battery Control Mode** (`Voltage` → TOU N Voltage, `Capacity (SOC)` → TOU N SOC). Baterie bez komunikace s BMS běží obvykle v napěťovém režimu.

**Konec pásma (TOU N End):** měnič konec pásma neukládá — pásmo končí tam, kde začíná další. *TOU N End* je proto **stejný registr jako TOU N+1 Time**: nastavení *TOU 1 End* na 06:00 posune začátek pásma 2 na 06:00 (*TOU 6 End* posune začátek pásma 1). Mezera mezi pásmy je samostatné pásmo: nastavte mu *Charge Source* na `Off` a *SOC* (nebo *Voltage*) na úroveň *Battery Low SOC*.

**Dálkové řízení (registry 1100–1111):** pro řízení třífázového měniče z externího regulátoru, protokol V105.4. Dálkový režim **má přednost před pracovním režimem i TOU**, proto je všech osm entit ve výchozím stavu **vypnutých**; registry se čtou jen tehdy, když je aspoň jedna z nich zapnutá. Pořadí zápisu: nejdřív zapněte **Remote Mode** (1100), hned potom zapište **Remote Mode Watchdog Time** (1101, 10–18000 s) — watchdog pak začne odpočítávat — a nakonec nastavte režimy řízení (1104–1106) a žádané hodnoty (1109–1111; zadávají se v %, posílají se po 0,1 %, tedy 90 % = 900). Watchdog z automatizace pravidelně obnovujte a nenechávejte dálkový režim zapnutý bez něj. Řízení vrátíte měniči volbou `Off` v **Remote Mode**. Vyzkoušel autor příspěvku [@mk-devs](https://github.com/mk-devs) na SUN-12K-SG05LP3-EU-SM2 s firmwarem MAIN 2107-1175-1809 a HMI 1001-C05F; jiné modely a starší firmware tyto registry mít nemusí.

**Modely:** SUN-5/6/8/10/12/15K-SG05LP3 sdílejí mapu registrů; model určuje jen horní meze některých ovládacích prvků podle datasheetu (proud baterie 120/135/190/210/240/280 A, u 15K vyšší limity výkonu). Model lze později změnit v **Nastavení ▸ Zařízení a služby ▸ Deye Modbus ▸ Konfigurovat**; ID entit se nemění.

### Jednofázové měniče (LP1) — experimentální

Mapa pro jednofázové hybridy (`sun_1ph_hybrid.yaml`) je **experimentální**: autor ji zatím nevyzkoušel na skutečném měniči, **prosíme o zpětnou vazbu** v [issues](https://github.com/Developer089/deye-modbus-ha/issues). Jednofázové měniče mají jiné rozložení registrů než třífázové (např. TOU sloty jsou v registrech 250–279). Všechny ovládací prvky jsou proto ve výchozím stavu **vypnuté** — zapněte jen ty, které potřebujete, a před změnou porovnejte hodnotu s displejem měniče.

### Nabíječky (SUN-EVSE) — experimentální

Nabíječky **SUN-EVSE11K01 a SUN-EVSE22K01** se přidávají jako **samostatné zařízení**: přidejte integraci podruhé a zvolte model nabíječky. Data se čtou přes vlastní WiFi logger nabíječky, ne přes měnič. Zadejte IP adresu nabíječky a port `8899` (Modbus unit ID se zjistí samo) a v dalším kroku **sériové číslo loggeru** z informací o zařízení na jeho webové stránce. Čtení funguje v režimu WiFi i LoRa.

K dispozici je stav nabíjení, celkový výkon, výkon, proud a napětí po fázích, limit výkonu a energie za den i celkem (celková po celých kWh). **Ve výchozím stavu se nabíječka jen čte:** Deye pro nabíječky nezveřejnil specifikaci Modbus. Registry zjistila komunita reverzním inženýrstvím a potvrdila je na více kusech 11K01 a 22K01 v provedení **EU-AC** ([ha-solarman #1073](https://github.com/davidrapan/ha-solarman/pull/1073), [evcc](https://github.com/evcc-io/evcc/pull/34202), [deye-solarman-evse-local](https://github.com/bobantonbob/deye-solarman-evse-local)); provedení **EU-EC** zatím potvrzené není. Autor mapu nevyzkoušel na skutečné nabíječce, [dejte prosím vědět](https://github.com/Developer089/deye-modbus-ha/issues/8), co funguje.

**Experimentální ovládání — na vlastní nebezpečí.**

> ⚠️ **EXPERIMENTÁLNÍ, NA VLASTNÍ NEBEZPEČÍ.** Ovládání vychází z registrů zjištěných komunitou, ne ze specifikace Deye. **Autor ho neověřil na skutečné nabíječce a neodpovídá za škody** na nabíječce, vozidle ani instalaci. Nastavený proud musí odpovídat kabelu, jističi a vozidlu. Nepoužívejte ho jako bezpečnostní vypnutí.

V možnostech nabíječky (**Konfigurovat**) zapněte **Povolit experimentální ovládání** (výchozí stav je vypnuto) a u SUN-EVSE22K01 nastavte počet připojených fází (3 nebo 1). Pak zapněte entity, které chcete; obě jsou ve výchozím stavu vypnuté: **Charging Allowed (Experimental)** nabíjení zastaví a spustí, **Charging Current Limit (Experimental)** nastaví proud 6–16 A (11K01) nebo 6–32 A (22K01). Při zastaveném nabíjení se proud jen zapamatuje pro další spuštění.

- Zapisuje se jen registr 18 (limit výkonu ve wattech, `0` = stop), na kterém se shodují všechny tři komunitní zdroje. Ampéry se přepočítávají při 230 V na fázi, skutečný proud se proto mírně liší.
- Funguje jen v režimu **WiFi**. V režimu LoRa limit určuje střídač, a příkazy se proto odmítnou.
- Každý příkaz zapíše nejvýš jednou a hodnotu zpětně přečte. Když ji nabíječka nepotvrdí, zobrazí se chyba a zápis se neopakuje. Pravidelné čtení nikdy nezapisuje.
- Po restartu Home Assistantu se zastaveným nabíjením začne další spuštění na 6 A, pokud předtím nenastavíte jiný proud.
- Zkušenost komunity: zastavená nabíječka nemusí zaznamenat nově připojené vozidlo a některá vozidla po takovém zastavení hlásí chybu.
- Vypnutí volby obě entity odstraní, ale nastavení nabíječky nezmění: poslední limit v ní zůstane.

### Upozornění

Zápisové entity a služby **mění nastavení měniče** a mohou ovlivnit jeho chování i baterii. Používejte na vlastní riziko. Pozor: měnič/logger přijímá **jen jedno Modbus spojení** — integrace se proto vylučuje se SolarMAN cloudem i s jiným Modbus dotazovačem.

### Podpora

Integrace je zdarma a s otevřeným kódem. Pokud vám ušetřila čas, můžete mi [koupit kávu](https://buymeacoffee.com/developer089) — je to zcela dobrovolné.
