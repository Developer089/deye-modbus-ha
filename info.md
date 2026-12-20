# Deye Modbus (Hybrid Inverter)

🇬🇧 [English](#english) · 🇨🇿 [Česky](#česky)

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-FFDD00.svg?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/developer089)

## English

Local Home Assistant integration for **Deye three-phase hybrid inverters** — SUN-\*K-SG04LP3 / SG05LP3 family, including the **SUN-12K-SG05LP3**, plus **experimental** support for single-phase hybrids (SG01LP1 / SG03LP1 / SG04LP1 / SG05LP1). It talks to the inverter directly over **Modbus TCP**, either through the Deye WiFi/LAN logger (default port **8899**) or an RS485-to-TCP gateway (port **502**). No cloud, no SolarMAN account.

### What you get

- **100% local** — nothing leaves your network, and it keeps working without internet.
- **Sensors:** PV strings, battery (SOC, voltage, power, temperature), grid import/export, per-phase grid/inverter/load, temperatures, plus daily and lifetime energy counters ready for the Energy dashboard.
- **Controls that mirror the inverter's setup screens:** work mode, energy pattern, solar sell, max sell / max solar power, battery charge and discharge currents, battery voltage and SOC limits, grid and generator charging, smart load, peak shaving.
- **Time of use:** master switch, weekdays, and 6 slots with start and end time, power, target voltage / SOC and charge source.
- **Guided setup:** pick the model, enter host, port, unit ID and scan interval. Transport (Modbus TCP or RTU-over-TCP), address offset and write mode are in the options.
- **Services** `write_register`, `write_registers` and `write_u32` for anything the entities do not cover.

Rarely used entities (PV3/PV4, per-phase detail, grid protection limits) ship **disabled by default** — enable them in the entity settings.

### Supported models

- Deye SUN-5K / 6K / 8K / 10K / 12K / 15K-SG05LP3 (3-phase hybrid)
- Deye SUN-5/6/8/10/12K-SG05LP3 (3-phase hybrid, generic)
- Deye SUN-5/6/8/10/12K-SG04LP3 (3-phase hybrid)
- Deye SUN-xK-SG01LP1 / SG03LP1 / SG04LP1 / SG05LP1 (1-phase hybrid) — **experimental**, not yet tested on a real inverter; all controls ship disabled. Feedback welcome.

### Quick start

1. Install via the Marketplace (or HACS before Home Assistant 2026.11), then **restart Home Assistant**.
2. **Settings ▸ Devices & Services ▸ Add Integration → "Deye Modbus"**.
3. Pick your model and enter the logger IP (e.g. `192.168.x.x`), port (`8899` for the Deye logger, `502` for an RS485↔TCP gateway), Modbus unit ID (`1`) and scan interval.

> The inverter accepts only **one Modbus connection at a time**, so this conflicts with SolarMAN cloud logging and other Modbus pollers on the same port.

> Controls write directly to the inverter's settings. The integration does not know your battery's safe limits — check a value before you change it.

### Support

This integration is free and open source. If it saves you time, you can [buy me a coffee](https://buymeacoffee.com/developer089) — entirely optional.

## Česky

Lokální integrace Home Assistantu pro **třífázové hybridní střídače Deye** — řada SUN-\*K-SG04LP3 / SG05LP3 včetně **SUN-12K-SG05LP3**, a **experimentálně** pro jednofázové hybridy (SG01LP1 / SG03LP1 / SG04LP1 / SG05LP1). Se střídačem komunikuje přímo přes **Modbus TCP**, buď přes WiFi/LAN logger Deye (výchozí port **8899**), nebo přes převodník RS485-TCP (port **502**). Bez cloudu a bez účtu SolarMAN.

### Co získáte

- **100% lokální provoz** — žádná data neopouštějí vaši síť a vše funguje i bez internetu.
- **Senzory:** FV stringy, baterie (SOC, napětí, výkon, teplota), odběr a dodávka do sítě, hodnoty po fázích pro síť, střídač i zátěž, teploty a denní i celkové čítače energie připravené pro panel Energie.
- **Ovládání odpovídající obrazovkám nastavení střídače:** pracovní režim, Energy Pattern, prodej do sítě, maximální prodejní a solární výkon, nabíjecí a vybíjecí proud baterie, napěťové a SOC meze baterie, nabíjení ze sítě a z generátoru, Smart Load, peak shaving.
- **Time of Use:** hlavní přepínač, dny v týdnu a 6 slotů se začátkem a koncem, výkonem, cílovým napětím / SOC a zdrojem nabíjení.
- **Průvodce nastavením:** vyberete model a zadáte adresu, port, ID jednotky a interval čtení. Typ přenosu (Modbus TCP nebo RTU-over-TCP), posun adres a režim zápisu jsou v možnostech integrace.
- **Služby** `write_register`, `write_registers` a `write_u32` pro vše, co entity nepokrývají.

Málo používané entity (PV3/PV4, detaily po fázích, ochranné meze sítě) jsou ve výchozím stavu **vypnuté** — zapnete je v nastavení dané entity.

### Podporované modely

- Deye SUN-5K / 6K / 8K / 10K / 12K / 15K-SG05LP3 (třífázový hybridní)
- Deye SUN-5/6/8/10/12K-SG05LP3 (třífázový hybridní, obecný)
- Deye SUN-5/6/8/10/12K-SG04LP3 (třífázový hybridní)
- Deye SUN-xK-SG01LP1 / SG03LP1 / SG04LP1 / SG05LP1 (jednofázový hybridní) — **experimentální**, zatím nevyzkoušeno na skutečném měniči; všechny ovládací prvky jsou ve výchozím stavu vypnuté. Prosíme o zpětnou vazbu.

### Rychlý start

1. Nainstalujte přes Marketplace (nebo přes HACS u Home Assistantu staršího než 2026.11) a **restartujte Home Assistant**.
2. **Nastavení ▸ Zařízení a služby ▸ Přidat integraci → „Deye Modbus"**.
3. Vyberte model a zadejte IP adresu loggeru (např. `192.168.x.x`), port (`8899` pro logger Deye, `502` pro převodník RS485↔TCP), Modbus ID jednotky (`1`) a interval čtení.

> Střídač přijímá jen **jedno Modbus spojení najednou**, takže integrace koliduje s cloudovým logováním SolarMAN a s dalšími Modbus klienty na stejném portu.

> Ovládací prvky zapisují přímo do nastavení střídače. Integrace nezná bezpečné meze vaší baterie — hodnotu si před změnou zkontrolujte.

### Podpora

Integrace je zdarma a s otevřeným kódem. Pokud vám ušetřila čas, můžete mi [koupit kávu](https://buymeacoffee.com/developer089) — je to zcela dobrovolné.

---

Full entity list, options, services and troubleshooting: [README](https://github.com/Developer089/deye-modbus-ha).
