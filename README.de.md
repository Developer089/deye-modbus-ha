# Deye Modbus für Home Assistant

[English](README.md) · [Česky](README.md#česky) · **Deutsch**

Lokale Home-Assistant-Integration für **dreiphasige Deye-Hybridwechselrichter** (Baureihen SUN-\*K-SG04LP3 / SG05LP3, einschließlich SUN-12K-SG05LP3), mit **experimenteller** Unterstützung für einphasige Hybridgeräte (SUN-\*K-SG01LP1 / SG03LP1 / SG04LP1 / SG05LP1). Sie spricht per Modbus TCP direkt mit dem WLAN-/LAN-Logger des Wechselrichters oder mit einem RS485-zu-TCP-Gateway – ohne Cloud und ohne SolarMAN-Konto. Die Wallboxen **Deye SUN-EVSE** lassen sich als eigenes Gerät hinzufügen ([experimentell](#wallboxen-sun-evse--experimentell)).

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Integration](https://img.shields.io/badge/type-local__polling-brightgreen.svg)](#)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-FFDD00.svg?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/developer089)
[![SolarML pilot](https://img.shields.io/badge/SolarML-join%20the%20pilot-F7B500.svg)](https://solarml.cz/de/pilot?utm_source=github&utm_medium=readme&utm_campaign=deye)

> Dies ist ein **benutzerdefiniertes Repository**. Es ist (noch) nicht im Standardkatalog enthalten und wird deshalb per Link hinzugefügt – siehe [Installation](#installation).

> Die Namen der Entitäten sind in allen Sprachen englisch. Sie entsprechen den Bezeichnungen auf dem Display des Wechselrichters und werden in dieser Anleitung unverändert verwendet.

## Intelligentere Steuerung mit SolarML (Pilotprogramm)

SolarML ist ein Add-on für Home Assistant, das Batteriespeicher, Wechselrichter, Wallbox und Warmwasserbereitung anhand von PV-Prognose, Hausverbrauch und Strompreisen plant und steuert. Bei dreiphasigen Deye-Niedervolt-Hybridgeräten (Baureihe SG04LP3) nutzt es derzeit eine eigene Modbus-Verbindung zum Wechselrichter und nicht die Entitäten dieser Integration: Es plant das Laden aus dem Netz, das Halten der Batterie und den Verkauf über die Time-of-Use-Tabelle des Wechselrichters. Das Auslesen ist an einem echten Wechselrichter geprüft, die Steuerung wird noch validiert. Diese Integration bleibt ohne SolarML uneingeschränkt nutzbar.

Wir suchen Pilottester mit Deye-Wechselrichtern. **[Am Pilotprogramm teilnehmen →](https://solarml.cz/de/pilot?utm_source=github&utm_medium=readme&utm_campaign=deye)**

---

## Funktionen

- 100 % **lokale Abfrage** über Modbus TCP – keine Daten verlassen dein Netzwerk.
- Direkte Verbindung zum WLAN-/LAN-Logger von Deye (Standardport **8899**) oder zu einem RS485↔TCP-Gateway (Elfin EW11, USR usw. – meist Port **502**).
- Geführte **Einrichtung**: Wechselrichtermodell aus der Liste wählen, dann Host, Port, Modbus-Geräte-ID und Abfrageintervall eingeben. YAML ist nicht nötig.
- Umfangreiche **Sensoren**: PV-Strings, Batterie, Netzbezug und Netzeinspeisung, Netz-, Wechselrichter- und Lastwerte je Phase, Temperaturen sowie Tages- und Gesamtzähler für das Energie-Dashboard.
- Schreibbare **Steuerelemente** als native Home-Assistant-Entitäten: Betriebsmodus, Solar Sell (Einspeisung), Laden aus Netz und Generator, Strom- und SOC-Grenzen der Batterie, maximale Einspeiseleistung und das vollständige Time-of-Use-Programm mit 6 Zeitfenstern.
- Grundlage ist eine lesbare **YAML-Registerkarte** – ein neues Modell ist nur eine neue Datei, ohne Codeänderung.
- **Optionen** für Abfrageintervall, Übertragung, Adress-Offset und serielle Parameter, jederzeit änderbar.
- **Aktionen** für den direkten Registerzugriff.
- `pymodbus` wird von Home Assistant automatisch installiert.

---

## Installation

### Home Assistant 2026.11 und neuer – Marketplace (empfohlen)

Mit Home Assistant 2026.11 hat der eingebaute **Marketplace** HACS abgelöst; HACS lässt sich dort nicht mehr installieren.

1. Öffne **Einstellungen ▸ Marketplace** (nur für Administratoren; beim ersten Besuch den Hinweis bestätigen).
2. Wähle oben rechts **Add from link**. Für benutzerdefinierte Repositorys wird ein verbundenes GitHub-Konto benötigt – falls es fehlt, fragt der Marketplace danach.
3. Gib unter **GitHub link** `https://github.com/Developer089/deye-modbus-ha` ein und wähle **Add**. Falls nach dem **Type** gefragt wird, wähle **Integration**.
4. Öffne die Seite des Repositorys und wähle **Install**.
5. **Starte Home Assistant neu.**
6. Gehe zu **Einstellungen ▸ Geräte & Dienste ▸ Integration hinzufügen** und suche nach **Deye Modbus**.

Wurde die Integration vor dem Upgrade über HACS installiert, wird sie automatisch übernommen und erhält weiterhin Updates unter **Einstellungen ▸ Updates**.

### Home Assistant vor 2026.11 – HACS

1. Öffne in Home Assistant **HACS**.
2. Öffne oben rechts das Menü **⋮ → Benutzerdefinierte Repositories**.
3. Füge die URL `https://github.com/Developer089/deye-modbus-ha` hinzu und wähle die Kategorie **Integration**.
4. Suche **Deye Modbus (Hybrid Inverter)** in der Liste und lade die Integration herunter.
5. **Starte Home Assistant neu.**
6. Gehe zu **Einstellungen ▸ Geräte & Dienste ▸ Integration hinzufügen** und suche nach **Deye Modbus**.

### Manuelle Installation

1. Kopiere den Ordner `custom_components/deye_modbus` aus diesem Repository in das Verzeichnis `/config/custom_components/` deiner Installation, sodass `/config/custom_components/deye_modbus/` entsteht.
2. **Starte Home Assistant neu.**
3. Füge die Integration über **Einstellungen ▸ Geräte & Dienste ▸ Integration hinzufügen → „Deye Modbus“** hinzu.

---

## Konfiguration

Beim Hinzufügen der Integration erscheint ein einziges Formular:

| Feld | Standard | Hinweise |
|------|----------|----------|
| **Wechselrichtermodell** | SUN-12K-SG05LP3 | Auswahlliste; bestimmt die mitgelieferte Registerkarte. |
| **Host / IP-Adresse** | — | IP-Adresse des Loggers oder des RS485↔TCP-Gateways, z. B. `192.168.x.x`. |
| **Port** | `8899` | Siehe „Welcher Port?“. |
| **Übertragung** | `tcp` | `solarman_v5` für Logger mit dem Protokoll Solarman V5, siehe unten. |
| **Modbus-Geräte-ID (Slave)** | `1` | Slave-Adresse. Bei `1` belassen, sofern sie nicht am Gateway geändert wurde. |
| **Abfrageintervall (s)** | `15` | Wie oft abgefragt wird, **5–300** Sekunden. |

### Welcher Port?

- **`8899`** – der **WLAN- oder LAN-Logger** von Deye/SolarMAN stellt Modbus TCP auf diesem Port bereit. Für die meisten Installationen mit dem Logger des Wechselrichters ist das die richtige Wahl.
- **`502`** – ein **RS485-zu-TCP-Gateway** eines anderen Herstellers (Elfin EW11, USR usw.) am Modbus-/BMS-RS485-Anschluss des Wechselrichters. Diese Geräte sprechen meist normales Modbus TCP auf Port 502.

Im Zweifel zuerst `8899` versuchen; kommen keine Daten, dann `502`.

### Logger mit dem Protokoll Solarman V5

Manche Logger sprechen auf Port 8899 nicht Modbus TCP, sondern **Solarman V5**. Im Protokoll stehen dann `Invalid Modbus protocol id` und empfangene Daten, die mit `0xa5` beginnen. Stelle in diesem Fall die **Übertragung** auf `solarman_v5` und gib die **Seriennummer des Loggers** ein (auf der Webseite des Loggers und meist auf seinem Aufkleber). Bei einem bereits hinzugefügten Wechselrichter geht das unter **Konfigurieren**.

Diese Übertragung ist für Wechselrichter **experimentell und nur lesend**: Es gibt die Sensoren, aber keine Steuerelemente und keine Schreibaktionen. Zum Steuern verwende ein RS485↔TCP-Gateway.

### IP-Adresse des Wechselrichters finden

Sieh in der DHCP-Liste deines Routers nach dem Logger (oft `Solarman*`, `IGEN*` oder die Seriennummer des Sticks) oder nutze die SolarMAN-App bzw. einen Netzwerkscanner. Eine feste DHCP-Zuweisung ist empfehlenswert, damit sich die Adresse nicht ändert.

---

## Unterstützte Modelle

### Dreiphasige Hybridgeräte (LP3)

Alle Modelle verwenden das Protokoll der dreiphasigen Niedervolt-Hybridgeräte (Gerätetyp `0x0500`) und dieselbe Registerkarte:

| Modellschlüssel | Bezeichnung | Max. Batteriestrom |
|-----------------|-------------|--------------------|
| `sun5k_sg05lp3` | Deye SUN-5K-SG05LP3 (dreiphasig) | 120 A |
| `sun6k_sg05lp3` | Deye SUN-6K-SG05LP3 (dreiphasig) | 135 A |
| `sun8k_sg05lp3` | Deye SUN-8K-SG05LP3 (dreiphasig) | 190 A |
| `sun10k_sg05lp3` | Deye SUN-10K-SG05LP3 (dreiphasig) | 210 A |
| `sun12k_sg05lp3` | Deye SUN-12K-SG05LP3 (dreiphasig) – Standard | 240 A |
| `sun15k_sg05lp3` | Deye SUN-15K-SG05LP3 (dreiphasig) | 280 A |
| `sun_sg05lp3_3ph` | Deye SUN-5/6/8/10/12K-SG05LP3 (dreiphasig, allgemein) | 240 A |
| `sun_sg04lp3_3ph` | Deye SUN-5/6/8/10/12K-SG04LP3 (dreiphasig) | 240 A |

Das Modell legt nur die Obergrenzen einiger Steuerelemente fest. Sie stammen aus den Datenblättern der Baureihe SG05LP3-EU-SM2: Lade- und Entladestrom der Batterie, Ladestrom aus Netz und Generator sowie beim 15K höhere Leistungsgrenzen (*Max Solar Power* bis 24000 W, die übrigen Leistungseinstellungen bis 18000 W; bei den anderen Modellen bleibt es bei 16000 W). Der Wechselrichter setzt zusätzlich seine eigenen Grenzen durch.

Das Modell lässt sich später unter **Einstellungen ▸ Geräte & Dienste ▸ Deye Modbus ▸ Konfigurieren** ändern. Die Entitäts-IDs bleiben gleich. Wenn du einen 15K mit dem 12K-Profil eingerichtet hast, stelle ihn dort auf 15K um. Wechsle nicht zwischen einem dreiphasigen und einem einphasigen Modell: Sie verwenden unterschiedliche Register.

Baugleiche Geräte anderer Marken (Sunsynk usw.) funktionieren in der Regel ebenfalls.

### Einphasige Hybridgeräte (LP1) – experimentell, Rückmeldungen willkommen

> ⚠️ **Experimentell.** Der Maintainer hat die einphasige Registerkarte noch nicht an einem echten Wechselrichter getestet. Bitte melde im [Issue-Tracker](https://github.com/Developer089/deye-modbus-ha/issues), was funktioniert und was nicht – ein Bild vom Display des Wechselrichters neben den Werten in Home Assistant hilft sehr.

| Modellschlüssel | Bezeichnung |
|-----------------|-------------|
| `sun_sg05lp1_1ph` | Deye SUN-xK-SG05LP1 (einphasig, experimentell) |
| `sun_sg04lp1_1ph` | Deye SUN-xK-SG04LP1 (einphasig, experimentell) |
| `sun_sg03lp1_1ph` | Deye SUN-xK-SG03LP1 (einphasig, experimentell) |
| `sun_sg01lp1_1ph` | Deye SUN-xK-SG01LP1 (einphasig, experimentell) |

Einphasige Deye-Hybridgeräte (Gerätetyp `0x0003`) haben eine **andere Registeraufteilung** als die dreiphasigen und deshalb eine eigene Karte, `maps/sun_1ph_hybrid.yaml`:

- **Sensoren** (aktiviert): PV1/PV2, SOC / Spannung / Strom / Leistung / Temperatur der Batterie, Spannung / Frequenz / Leistung des Netzes, Wechselrichterleistung, Lastleistung, DC- und AC-Temperatur sowie Tages- und Gesamtzähler für das Energie-Dashboard. PV3/PV4, Netz-CT und -Strom, Wechselrichterdetails, Generatorleistung und Umgebungstemperatur sind vorhanden, aber standardmäßig deaktiviert.
- **Steuerelemente**: Betriebsmodus, Energy Pattern, Solar Sell, maximale Einspeise- und Solarleistung, Zero-Export-Leistung, Batterieströme, SOC- und Spannungsgrenzen, Laden aus dem Netz und Time of Use (Hauptschalter, Wochentage, 6 Zeitfenster mit Beginn / Ende / Leistung / Spannung / SOC / Ladequelle). Die Namen sind dieselben wie bei der dreiphasigen Karte, die Register nicht (z. B. liegen die TOU-Zeitfenster in 250–279 statt in 148–177). Die vier LP1-Einträge stehen für ganze Baureihen und behalten daher die Grenzen der Karte (Batterieströme bis 240 A, Leistungen bis 16000 W); der Wechselrichter setzt seine eigenen Nennwerte durch.
- **Alle Steuerelemente sind standardmäßig deaktiviert.** Aktiviere nur, was du brauchst, und vergleiche den Wert mit dem Display des Wechselrichters, bevor du etwas änderst.

Die Registeraufteilung stammt aus öffentlichen Quellen: dem Deye-Modbus-Protokoll für einphasige Hybridgeräte (V118, wie von [ha-solarman](https://github.com/davidrapan/ha-solarman) referenziert), den einphasigen Definitionen von [kellerza/sunsynk](https://github.com/kellerza/sunsynk) und einem Community-Fork dieser Integration, der bereits LP1-Wechselrichter ausliest.

### Wallboxen (SUN-EVSE) – experimentell

| Modellschlüssel | Bezeichnung |
|-----------------|-------------|
| `sun_evse11k01` | Deye SUN-EVSE11K01 (Wallbox, experimentell) |
| `sun_evse22k01` | Deye SUN-EVSE22K01 (Wallbox, experimentell) |

Die Wallbox ist ein **eigenes Gerät**: Füge die Integration ein zweites Mal hinzu und wähle das Wallbox-Modell. Ausgelesen wird sie über ihren eigenen WLAN-Logger, nicht über den Wechselrichter.

1. Verbinde die Wallbox mit deinem WLAN. Das Auslesen funktioniert in beiden Kommunikationsmodi, WiFi und LoRa.
2. Gib die IP-Adresse der Wallbox und Port `8899` ein. Das Feld *Modbus-Geräte-ID* wird ignoriert; die Integration findet die richtige ID (162 oder 3) selbst.
3. Gib im nächsten Schritt die **Seriennummer des Loggers** ein. Sie steht in den Geräteinformationen auf der Webseite des Loggers (IP-Adresse der Wallbox im Browser öffnen).

Verfügbar sind Ladezustand, Leistung, Strom und Spannung je Phase, Gesamtleistung, Leistungsgrenze, Energie heute und gesamt (gesamt in ganzen kWh), Kommunikationsmodus und Nennleistung. Startmodus, Fehlercode, Relaistemperaturen und die Netzspannung L2/L3 sind standardmäßig deaktiviert.

**Standardmäßig wird die Wallbox nur ausgelesen.** Deye hat für die Wallboxen keine Modbus-Spezifikation veröffentlicht. Die Register (`maps/sun_evse.yaml`) hat die Community per Reverse Engineering ermittelt und an mehreren 11K01 und 22K01 mit dem Zusatz **EU-AC** bestätigt: [ha-solarman #1073](https://github.com/davidrapan/ha-solarman/pull/1073), [evcc](https://github.com/evcc-io/evcc/pull/34202) und [deye-solarman-evse-local](https://github.com/bobantonbob/deye-solarman-evse-local). Die Variante **EU-EC** ist noch nicht bestätigt. Der Maintainer hat die Karte nicht an einer echten Wallbox getestet – bitte [melde](https://github.com/Developer089/deye-modbus-ha/issues/8), was funktioniert.

#### Experimentelle Steuerung – auf eigene Gefahr

> ⚠️ **EXPERIMENTELL, AUF EIGENE GEFAHR.** Die Steuerung beruht auf Registern, die die Community ermittelt hat, nicht auf einer Spezifikation von Deye. **Der Autor hat sie nicht an einer echten Wallbox geprüft und übernimmt keine Haftung** für Schäden an Wallbox, Fahrzeug oder Installation. Der eingestellte Strom muss zu Kabel, Leitungsschutzschalter und Fahrzeug passen. Nutze sie nicht als Sicherheitsabschaltung.

Dafür sind zwei bewusste Schritte nötig:

1. **Einstellungen ▸ Geräte & Dienste ▸ Deye Modbus ▸ Konfigurieren** beim Eintrag der Wallbox: **Experimentelle Steuerung aktivieren** einschalten (standardmäßig aus). Beim SUN-EVSE22K01 außerdem die Zahl der angeschlossenen Phasen einstellen (3 oder 1).
2. Die gewünschten Entitäten aktivieren; beide sind standardmäßig deaktiviert:
   - **Charging Allowed (Experimental)** – Schalter, stoppt und startet das Laden.
   - **Charging Current Limit (Experimental)** – 6–16 A beim 11K01, 6–32 A beim 22K01. Bei gestopptem Laden wird der Wert nur für den nächsten Start gemerkt.

Gut zu wissen:

- Geschrieben wird ausschließlich Register 18: die Leistungsgrenze in Watt, `0` = Stopp. Nur bei dieser Steuerung stimmen alle drei Community-Quellen überein. Ein Register für den Strom gibt es nicht, daher wird mit 230 V je Phase umgerechnet; der tatsächliche Strom weicht je nach Netzspannung leicht ab.
- Sie funktioniert nur im **WiFi**-Modus der Wallbox. Im LoRa-Modus gibt der Wechselrichter die Grenze vor, Befehle werden deshalb abgelehnt.
- Jeder Befehl schreibt höchstens einmal, danach wird der Wert zurückgelesen. Bestätigt die Wallbox ihn nicht, erscheint ein Fehler; der Schreibvorgang wird nicht wiederholt. Die regelmäßige Abfrage schreibt nie.
- Nach einem Neustart von Home Assistant bei gestopptem Laden beginnt der nächste Start mit 6 A, sofern du vorher keinen anderen Strom einstellst.
- Aus der Community bekannt: Im gestoppten Zustand erkennt die Wallbox ein neu angeschlossenes Fahrzeug möglicherweise nicht, und manche Fahrzeuge melden nach einem solchen Stopp einen Fehler.
- Das Ausschalten der Option entfernt beide Entitäten. An der Wallbox ändert es nichts: Eine gesetzte Grenze bleibt bestehen, bis etwas anderes sie ändert.

---

## Übersicht der Entitäten

### Sensoren (Auswahl)

| Bereich | Entitäten |
|---------|-----------|
| Status | Run State, Grid Connection (dreiphasig: Netzrelais geschlossen oder offen) |
| PV | Spannung, Strom und Leistung von PV1/PV2 (PV3/PV4 vorhanden, standardmäßig deaktiviert) |
| Batterie | SOC, Spannung, Strom, Leistung, Temperatur (korrigierte Kapazität standardmäßig deaktiviert) |
| Batterie-BMS | Lade-/Entladestromgrenze, Lade-/Entladespannung, SOC und Temperatur vom BMS einer Lithiumbatterie, Register 210–217 (standardmäßig deaktiviert) |
| Netz / CT | Netzspannung L1–L3, Frequenz, Leistung je Phase, gesamte Netzleistung (Netzbezug +, Netzeinspeisung −) |
| Wechselrichter | Gesamtleistung (Spannungen je Phase und Frequenz standardmäßig deaktiviert) |
| Last | Gesamte Lastleistung (Leistung und Spannung je Phase standardmäßig deaktiviert) |
| Backup / Generator | Backup-Leistung, Spannung und Leistung des Generators (standardmäßig deaktiviert) |
| Temperaturen | AC-Temperatur (Kühlkörper), DC-Temperatur |
| Energie – heute | PV-Erzeugung, Laden/Entladen der Batterie, Netzbezug/Netzeinspeisung, Lastverbrauch |
| Energie – gesamt | PV-Erzeugung, Laden/Entladen der Batterie, Netzbezug/Netzeinspeisung, Lastverbrauch (32-Bit-Gesamtzähler) |

### Steuerelemente

| Typ | Entitäten |
|-----|-----------|
| Schalter | Inverter On/Off, Solar Sell (Export), Grid Charge Enable, Generator Charge Enable, Grid Charge Signal, Generator Charge Signal, Generator Force, Grid / Generator Peak Shaving, Micro Inverter Export Cutoff, On Grid Always On |
| Auswahl | Work Mode (Selling First / Zero Export To Load / Zero Export To CT), Energy Pattern (Battery First / Load First), Generator Port Mode (Generator / Smart Load / Micro Inv Input) |
| Zahl | Max Sell Power (Register 143), Max Solar Power (Register 340), Active Power Regulation, Battery Max Charge/Discharge Current, Grid Charge Current, Battery Shutdown/Restart/Low SOC, Battery Capacity, Grid Voltage High/Low |
| Zahl (Batterie) | Equalization / Absorption / Float / Empty / Shutdown / Restart / Low Voltage, Zyklus und Dauer der Ausgleichsladung, Temperaturkompensation, Innenwiderstand, Ladewirkungsgrad |
| Zahl (Laden) | Grid Charge Start Voltage / SOC, Generator Charge Start Voltage / SOC, Generator Charge Current, Generator Max Run Time / Cooling Time / Min Solar Power |
| Zahl (Sonstiges) | Zero Export Power, Smart Load On / Off Voltage und SOC, Grid / Generator Peak Shaving Power, Grid Reconnect Time, Grid Frequency High/Low, AC Couple Frequency High |
| Time of Use | Hauptschalter und Wochentage sowie 6 Zeitfenster × Time / End / Power / Voltage / SOC / Charge Source (Off / Grid / Generator / Grid + Generator) / Sell |
| Fernsteuerung (dreiphasig, standardmäßig deaktiviert) | Remote Mode, Remote Mode Watchdog Time, Remote Power / Battery / AC Power Control Mode, Remote Battery Power, Remote Battery SOC, Remote Output Power (Register 1100–1111, Protokoll V105.4) – siehe [Fernsteuerung](#fernsteuerung-register-11001111) |

### Time of Use (TOU)

Die Entitäten entsprechen der Tabelle *Time of Use* auf dem Display des Wechselrichters:

- **Time Of Use** schaltet den gesamten Zeitplan ein oder aus; **TOU Day 1 Monday … TOU Day 7 Sunday** wählen die Wochentage (alle acht liegen in Register 146).
- **TOU N Time** ist der Beginn von Zeitfenster N. Es dauert bis zum Beginn des nächsten; auf Zeitfenster 6 folgt wieder Zeitfenster 1. Zeiten werden wie am Wechselrichter auf 5 Minuten abgerundet.
- **TOU N End** ist das Ende von Zeitfenster N. Der Wechselrichter kennt keine Endzeit, daher ist dies **dasselbe Register wie TOU N+1 Time**: *TOU 1 End* auf 06:00 verschiebt den Beginn von Zeitfenster 2 auf 06:00 (*TOU 6 End* verschiebt den Beginn von Zeitfenster 1). Nimm, was dir leichter fällt; beide zeigen immer dieselbe Zeit.
- **TOU N Power** begrenzt die Batterieleistung (W) im Zeitfenster.
- **TOU N Voltage** / **TOU N SOC** ist das Niveau, auf dem die Batterie im Zeitfenster gehalten wird: Sie wird bis dahin entladen und, wenn eine Ladequelle erlaubt ist, bis dahin geladen. Der Wechselrichter nutzt **nur einen der beiden Werte** – welchen, zeigt der Sensor **Battery Control Mode** (`Voltage` → TOU N Voltage, `Capacity (SOC)` → TOU N SOC). Batterien ohne BMS-Kommunikation laufen normalerweise im Spannungsmodus.
- **TOU N Charge Source** erlaubt im Zeitfenster das Laden aus dem Netz und/oder vom Generator.
- **TOU N Sell** (nur dreiphasig) ist die Option *Sell* des Zeitfensters am Wechselrichter. Getestet an einem SUN-12K-SG05LP3; andere Modelle und ältere Firmware haben sie möglicherweise nicht.

**Pausen zwischen Zeitfenstern.** Die sechs Zeitfenster decken immer den ganzen Tag ab, eine „Pause“ ist also ein eigenes Zeitfenster. Damit in Zeitfenster N nichts Besonderes geschieht, setze *TOU N Charge Source* auf `Off` und *TOU N SOC* (oder *TOU N Voltage*) auf den Wert von *Battery Low SOC*: Die Batterie verhält sich dann wie ohne Time of Use.

Eigene Register für Lade- und Entladeleistung gibt es bei diesen Wechselrichtern nicht: Das Laden begrenzen *Battery Max Charge Current* und *Grid Charge Current*, das Entladen *TOU N Power* und *Battery Max Discharge Current*.

### Fernsteuerung (Register 1100–1111)

Zum Steuern eines dreiphasigen Wechselrichters durch einen externen Regler, Protokoll V105.4. Der Fernsteuermodus **hat Vorrang vor Betriebsmodus und Time of Use**, deshalb sind alle acht Entitäten **standardmäßig deaktiviert**. Die Register werden nur abgefragt, solange mindestens eine der Entitäten aktiviert ist.

Schreibe die Register in dieser Reihenfolge:

1. **Remote Mode** (Register 1100) – einen Modus wählen, um die Fernsteuerung einzuschalten.
2. **Remote Mode Watchdog Time** (Register 1101, 10–18000 s) – direkt danach schreiben; der Watchdog zählt dann herunter. Schreibe den Wert in deiner Automation regelmäßig neu. Er ist das Sicherheitsnetz für den Fall, dass Home Assistant nicht mehr schreibt – lass den Fernsteuermodus also nicht ohne ihn eingeschaltet.
3. Steuerungsarten (1104–1106) und Sollwerte setzen. In den Integrationseinstellungen kann gewählt werden, ob *Remote Battery Power* (1109) und *Remote Output Power* (1111) in % oder W angezeigt werden. Standard ist %, dabei wird 90 % als 900 geschrieben. W wird anhand der Nennleistung des gewählten Modells umgerechnet; bei den generischen Modellen muss die Nennleistung in den Optionen eingetragen werden. Das Register hat Schritte von 0,1 % der Nennleistung (12 W beim 12K), der zurückgelesene Wert kann daher leicht abweichen. Mit der Einheit ändert sich auch, was deine Automationen schreiben: Passe sie gleichzeitig an. *Remote Battery SOC* (1110) bleibt immer in %.

Um die Steuerung an den Wechselrichter zurückzugeben, setze **Remote Mode** auf `Off`.

Getestet vom Autor des Beitrags, [@mk-devs](https://github.com/mk-devs), an einem SUN-12K-SG05LP3-EU-SM2 mit Firmware MAIN 2107-1175-1809 und HMI 1001-C05F. Andere Modelle und ältere Firmware haben diese Register möglicherweise nicht.

> **Standardmäßig deaktivierte Entitäten.** Damit das Gerät übersichtlich bleibt, sind einige Entitäten deaktiviert: PV3/PV4, Wechselrichter- und Lastdetails je Phase, Generator/Backup, Netzschutzgrenzen und einige selten geänderte Batterieparameter. Du aktivierst sie in der **Entitätenliste** des Geräts: Entität öffnen → **Einstellungen** → *Aktiviert* einschalten.

---

## Optionen

Öffne die Integration und wähle **Konfigurieren** (kein Neustart nötig, der Eintrag wird neu geladen):

- **Abfrageintervall** – 5–300 s.
- **Einheit der Remote-Leistungswerte** und **Nennleistung des Wechselrichters** – nur bei dreiphasigen Modellen, siehe Fernsteuerung.
- **Übertragung** – `tcp` (normales Modbus TCP), `rtutcp` (RTU-Rahmen über eine einfache TCP-Verbindung, für manche Gateways) oder `solarman_v5` (nur lesend, siehe [Logger mit dem Protokoll Solarman V5](#logger-mit-dem-protokoll-solarman-v5)).
- **Seriennummer des Loggers** – nur für `solarman_v5`.
- **Adress-Offset** – Korrektur für Gateways, die die Registeradressen verschieben.
- **Serielle Parameter** – Baudrate, Datenbits, Parität (N/E/O), Stoppbits (nur für `rtutcp`).
- **Funktionscode zum Schreiben** – Modbus-Funktionscode, mit dem ein Steuerelement (Zahl / Auswahl / Schalter) ein einzelnes Register schreibt:
  - `fc16` *(Standard)* – „Write Multiple Registers“ mit einem Wert. So schreibt es das Protokolldokument von Deye vor. Viele Wechselrichter und Logger von Deye **ignorieren FC06 stillschweigend**; das zeigt sich als `No response received after 3 retries` und als Wert, der sich nie ändert.
  - `fc06` – „Write Single Register“ (Verhalten bis v0.1.1). Nur verwenden, wenn dein Gateway FC16 nicht unterstützt.

---

## Aktionen

Für den direkten Registerzugriff, z. B. unter **Entwicklerwerkzeuge ▸ Aktionen**. Adressen sind dezimal und werden **ohne** den eingestellten Adress-Offset angegeben. Benutzer brauchen Administratorrechte, um diese Aktionen aufzurufen.

Jeder Aufruf braucht `config_entry_id`, also den Wechselrichter, in den geschrieben wird. Die ID findest du, indem du unter **Entwicklerwerkzeuge ▸ Aktionen** den Wechselrichter auswählst und in den YAML-Modus wechselst.

| Aktion | Zweck | Wichtige Felder |
|--------|-------|-----------------|
| `deye_modbus.write_register` | Ein Holding-Register schreiben (nutzt die Option für den Funktionscode, standardmäßig FC16). | `config_entry_id`, `address`, `value` (0–65535) |
| `deye_modbus.write_registers` | Liste von 16-Bit-Werten ab einer Adresse schreiben (FC16). | `config_entry_id`, `address`, `values` (Liste mit 1–123 Werten, je 0–65535) |
| `deye_modbus.write_u32` | 32-Bit-Wert in zwei Register schreiben (FC16). | `config_entry_id`, `address`, `value` (0–4294967295), `word_order` (`high_low` Standard / `low_high`) |

Beispiel:

```yaml
action: deye_modbus.write_register
data:
  config_entry_id: DEINE_CONFIG_ENTRY_ID
  address: 145      # Solar Sell aktivieren
  value: 1
```

---

## Funktionsweise / Hinweise zu Modbus

- **Gelesen wird ausschließlich mit Funktionscode `0x03` (FC03, Holding-Register lesen)** – bei diesem Wechselrichter liegen sowohl die Messwerte als auch die Einstellungen in den Holding-Registern. Geschrieben wird mit FC16 – Deye ignoriert FC06.
- **32-Bit-Energiezähler sind mit dem niederwertigen Wort zuerst gespeichert** (`word_order: low_high`). Die Integration setzt sie automatisch zusammen.
- **Temperaturen** haben einen Offset von 1000 und die Skalierung 0,1, also `°C = (Rohwert − 1000) × 0,1`.
- **Vorzeichenbehaftete Werte** (Leistung und Strom von Batterie, Netz und Last) werden als Zweierkomplement gelesen. Die gesamte Netzleistung ist **bei Netzbezug positiv, bei Netzeinspeisung negativ**.
- Die Registerkarte ist eine einfache YAML-Datei (`custom_components/deye_modbus/maps/sun_3ph_hybrid.yaml`) auf Grundlage des offiziellen Modbus-Protokolls von Deye für dreiphasige Energiespeichersysteme.

---

## Fehlerbehebung

- **Keine Daten / Entitäten nicht verfügbar.** Prüfe den **Port** (`8899` für den Deye-Logger, `502` für ein RS485↔TCP-Gateway) und die **Modbus-Geräte-ID** (meist `1`). Stelle sicher, dass die IP-Adresse vom Home-Assistant-Host aus erreichbar ist (`ping`) und die Firmware des Loggers aktuell ist.
- **Nur ein Modbus-Master gleichzeitig.** Wechselrichter bzw. Logger akzeptieren nur **eine** Modbus-Verbindung. Diese Integration **kollidiert daher mit der SolarMAN-Cloud und jeder weiteren Modbus-Abfrage** (zweite Integration, Node-RED usw.). Bei aktiver SolarMAN-App oder -Cloud sind Aussetzer möglich – verzichte auf die Cloud-Aufzeichnung oder frage über ein eigenes RS485-Gateway ab.
- **Ein Steuerelement bewirkt nichts / Zeitüberschreitung beim Schreiben.** Prüfe, ob in den Optionen `fc16` als Funktionscode zum Schreiben eingestellt ist. Fehlgeschlagene Schreibvorgänge protokolliert `custom_components.deye_modbus.coordinator`; außerdem erscheint eine Fehlermeldung in der Oberfläche.
- **Gelegentliche Zeitüberschreitungen.** Erhöhe das **Abfrageintervall**, reduziere konkurrierende Verbindungen oder verbessere das WLAN-Signal am Logger. Bei unzuverlässigen Gateways hilft eventuell die Übertragung `rtutcp`.
- **Falsche oder verschobene Werte.** Wenn ein Gateway die Adressen verschiebt, stelle in den Optionen einen **Adress-Offset** ein.

---

## Haftungsausschluss

Die Steuerelemente und Aktionen **schreiben Einstellungen in deinen Wechselrichter**. Änderungen an Betriebsmodus, Einspeise- und Ladeverhalten, SOC- und Stromgrenzen, Netzschutz oder Time of Use **können den Betrieb des Wechselrichters beeinflussen**, einschließlich Batterielebensdauer und Netzverhalten. Die Nutzung erfolgt auf eigene Gefahr; die Autoren übernehmen keine Haftung für Schäden oder Verluste. Lass die schreibenden Entitäten im Zweifel deaktiviert und nutze die Integration nur zur Überwachung. Dieses Projekt steht in keiner Verbindung zu Deye und wird von Deye nicht unterstützt.

---

## Unterstützung

Die Integration ist kostenlos und quelloffen. Wenn sie dir Zeit spart, kannst du mir [einen Kaffee spendieren](https://buymeacoffee.com/developer089) – völlig freiwillig.

## Danksagung

- Architektur nach dem Vorbild einer **Growatt-Modbus**-Integration für Home Assistant (Koordinator und YAML-Registerkarte).
- Registerkarte auf Grundlage der **offiziellen Modbus-Dokumentation von Deye** für dreiphasige Energiespeicher-Wechselrichter (Hybrid).
- Einphasige Karte abgeglichen mit [kellerza/sunsynk](https://github.com/kellerza/sunsynk), [ha-solarman](https://github.com/davidrapan/ha-solarman) und einem Community-Fork dieser Integration.
- Fernsteuerungsregister von [@mk-devs](https://github.com/mk-devs).
- Wallbox-Register aus der Community-Arbeit in [ha-solarman #1073](https://github.com/davidrapan/ha-solarman/pull/1073), [evcc](https://github.com/evcc-io/evcc/pull/34202) und [deye-solarman-evse-local](https://github.com/bobantonbob/deye-solarman-evse-local).
- Basiert auf [`pymodbus`](https://github.com/pymodbus-dev/pymodbus).
