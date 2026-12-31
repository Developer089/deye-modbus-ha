# Changelog

## Unreleased

### Added
- **Experimental, read-only** support for inverters behind a logger that speaks the Solarman V5 protocol (#31). Choose the transport `solarman_v5` and enter the logger's serial number, when adding the inverter or later in the options. Controls and write actions are not available over this transport. Tested only against a simulated logger, not on a real inverter.
- Option **Watt values between two register steps** for the remote power setpoints in watts (#29, thanks @mk-devs): round to the nearest step (default, as before), round down, or reject the value with an error. One step is 0.1 % of the rated power.

### Fixed
- The remote power setpoints in watts show the exact value of the register when the rated power is not a multiple of 1000 W, for example 12.5 W instead of 12 W on a 12.5 kW inverter (#29).

## 0.6.0

### Added
- **TOU 1 Sell … TOU 6 Sell** switches for three-phase inverters (#26, thanks @btomala): the *Sell* option of each time-of-use slot, bit 5 of registers 172–177. The other bits of the register, such as the charge source, are kept. Tested by the contributor on a SUN-12K-SG05LP3; not verified on other models.

### Verified
- The remote power setpoints in watts, new in 0.4.0: on the contributor's inverter the delivered power matches the set value (#23, thanks @mk-devs).

## 0.5.0

### Breaking
- The actions `write_register`, `write_registers` and `write_u32` need a new field, **`config_entry_id`**: the inverter to write to. Add it to automations and scripts that use them. The easiest way is to pick the inverter under **Developer tools ▸ Actions** and switch to YAML mode. Entities are not affected.
- When a user calls these actions directly, the user must be an administrator. Automations keep working.

### Fixed
- With several inverters, the write actions always wrote to the one that was loaded last. They now write to the chosen one.
- The write actions no longer use the closed connection of an unloaded inverter. They report an error instead.
- Addresses and values are checked before anything is written. Values out of range are refused; before, they were cut to 16 or 32 bits.

## 0.4.0

### Added
- *Remote Battery Power* and *Remote Output Power* can be shown and set in watts instead of percent (#19, thanks @mk-devs). Choose the unit in the integration options; the default stays %. The generic models also need the inverter's rated power; changing the model fills in its rated power when it is known (#23). Not yet verified on a real inverter.
- **Grid Connection** sensor for three-phase inverters (#22, thanks @btomala): shows whether the grid relay is closed (`on-grid`) or open (`off-grid`), from register 552. It reports the relay, not the state of the utility supply. Tested by the contributor on a SUN-12K-SG05LP3.
- **Battery BMS** sensors for three-phase inverters, registers 210–217: charge and discharge current limits, charge and discharge voltages, SOC and temperature as reported by a lithium battery's BMS. The current limits show why the inverter charges below its own settings, for example when a cold battery asks for less current. All six are disabled by default, because batteries without BMS communication read 0. Tested on a SUN-12K-SG05LP3 with a 16 kWh LiFePO4 battery. (#21, thanks @jossebe)

### Changed
- *Active Power Regulation* and the remote setpoints in % can be set in steps of 0.1 %, which is the resolution of the registers.

## 0.3.1

### Added
- **Experimental control of the SUN-EVSE chargers, at your own risk** (#8): start/stop and a current limit (6–16 A for the 11K01, 6–32 A for the 22K01). It is off by default: turn on *Enable experimental control* in the charger's options, then enable the two entities. It is based on community registers, not on a Deye specification, and has not been verified on a real charger. Only the power limit (register 18) is written, once per command, and then read back; it works only in the charger's WiFi mode.

### Unchanged
- Without the new option the charger stays read-only. Inverters are not affected.

## 0.3.0

### Added
- **Remote control** entities for three-phase inverters, registers 1100–1111 of protocol V105.4 (#11, thanks @mk-devs): remote mode, watchdog, control modes and battery power / SOC / output power setpoints. They override work mode and time of use, so all of them are disabled by default. Write order: remote mode (1100) first, then the watchdog (1101).
- **Experimental, read-only** support for the Deye SUN-EVSE11K01 / SUN-EVSE22K01 EV chargers (#8), added as a separate device: charging state, power, current, voltage, power limit and energy. It reads the charger through its own WiFi logger (Solarman V5, port 8899) and needs the logger serial number. Deye has not published a specification; the registers come from community work confirmed on several EU-AC units. Not yet tested by the maintainer, feedback welcome.
- German translation of the setup, options and actions, and a German README (`README.de.md`). The actions are now translated into Czech as well.
- Register maps can mark controls as `optional`: their registers are only polled while the entity is enabled, and a failed read does not affect the other entities.

### Fixed
- The options form shows a readable message when a value is not valid.

## 0.2.0

### Added
- Model choices for the SUN-5K, 6K, 8K, 10K and 15K-SG05LP3 (#12). They use the same register map as the 12K, with control limits taken from the Deye datasheets: battery charge/discharge, grid charge and generator charge current max 120 / 135 / 190 / 210 / 240 / 280 A (5K … 15K). The 15K also allows up to 24000 W for *Max Solar Power* and 18000 W for the other power settings.
- The inverter model can now be changed in the integration options. Entity IDs stay the same.
- **TOU 1 End … TOU 6 End** time entities (#13). Each one shows and sets when its slot ends. The inverter has no end-time register: a slot ends where the next one starts, so *TOU N End* writes the start of slot N+1 (*TOU 6 End* writes the start of slot 1).
- **Experimental** register map for Deye single-phase low-voltage hybrids (SUN-xK-SG01LP1 / SG03LP1 / SG04LP1 / SG05LP1), selectable in the model dropdown (#4). Sensors for PV, battery, grid, inverter, load, temperatures and energy counters; controls for work mode, export limits, battery limits, grid charging and time of use, including the TOU N End entities. Not yet tested on a real inverter, so every control ships disabled by default. Feedback welcome.
- Register maps can describe a 32-bit counter whose high word is not next to the low word (`high_address`), needed for the single-phase grid import total.
- Tests for the model limits, the TOU end entities, all register maps and the coordinator's decoding, run in CI.

### Unchanged
- Existing entities, their entity IDs and limits for the 12K, the generic SG05LP3 and the SG04LP3 choices.

## 0.1.4 and earlier

See the [GitHub releases](https://github.com/Developer089/deye-modbus-ha/releases).
