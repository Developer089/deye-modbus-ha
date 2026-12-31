"""Constants for the Deye Modbus integration."""
from __future__ import annotations
from typing import Final

DOMAIN: Final = "deye_modbus"

# --- Config / options keys ---
CONF_HOST: Final = "host"
CONF_PORT: Final = "port"
CONF_UNIT_ID: Final = "unit_id"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_MODEL: Final = "model"
CONF_TRANSPORT: Final = "transport"
CONF_BAUDRATE: Final = "baudrate"
CONF_BYTESIZE: Final = "bytesize"
CONF_PARITY: Final = "parity"
CONF_STOPBITS: Final = "stopbits"
CONF_ADDR_OFFSET: Final = "address_offset"
CONF_WRITE_MODE: Final = "write_mode"
CONF_LOGGER_SERIAL: Final = "logger_serial"
CONF_EXPERIMENTAL_CONTROL: Final = "experimental_control"
CONF_CHARGER_PHASES: Final = "charger_phases"
CONF_RATED_POWER: Final = "rated_power"
CONF_REMOTE_POWER_UNIT: Final = "remote_power_unit"
CONF_WATT_STEP_POLICY: Final = "watt_step_policy"
REMOTE_POWER_UNIT_PERCENT: Final = "percent"
REMOTE_POWER_UNIT_WATT: Final = "watt"
WATT_STEP_POLICY_ROUND_DOWN: Final = "round_down"
WATT_STEP_POLICY_REJECT: Final = "reject"
WATT_STEP_POLICY_ROUND: Final = "round"
WATT_STEP_POLICIES: Final = (
    WATT_STEP_POLICY_ROUND_DOWN,
    WATT_STEP_POLICY_REJECT,
    WATT_STEP_POLICY_ROUND,
)
DEFAULT_WATT_STEP_POLICY: Final = WATT_STEP_POLICY_ROUND
REMOTE_POWER_UNITS: Final = (
    REMOTE_POWER_UNIT_PERCENT,
    REMOTE_POWER_UNIT_WATT,
)

# --- Defaults ---
# Deye WiFi/LAN loggers expose Modbus TCP on 8899 by default. Third-party
# RS485<->TCP gateways (Elfin EW11, USR, ...) usually use 502.
DEFAULT_PORT: Final = 8899
DEFAULT_UNIT_ID: Final = 1
DEFAULT_SCAN_SECONDS: Final = 15
MIN_SCAN_SECONDS: Final = 5
MAX_SCAN_SECONDS: Final = 300
DEFAULT_TRANSPORT: Final = "tcp"
DEFAULT_ADDR_OFFSET: Final = 0
DEFAULT_REMOTE_POWER_UNIT: Final = REMOTE_POWER_UNIT_PERCENT
MIN_RATED_POWER: Final = 1000
MAX_RATED_POWER: Final = 100000

# Some loggers wrap Modbus in the Solarman V5 protocol on port 8899. Inverters
# behind them are read-only so far.
TRANSPORT_SOLARMAN_V5: Final = "solarman_v5"
TRANSPORTS: Final = ("tcp", "rtutcp", TRANSPORT_SOLARMAN_V5)

# EV chargers are always reached that way. They answer on one of these Modbus IDs.
CHARGER_UNIT_IDS: Final = (162, 3)
CHARGER_DEVICE_TYPE: Final = 0x0904

# Function code used when a control entity writes a single 16-bit register.
# Deye hybrid inverters (per the official Deye Modbus protocol document) only
# accept writes via FC16 "Write Multiple Registers"; FC06 requests are silently
# dropped by many firmware/logger combinations, which surfaces as a timeout.
# FC16 with a single register is a valid Modbus request, so it is the default.
WRITE_MODE_FC16: Final = "fc16"
WRITE_MODE_FC06: Final = "fc06"
WRITE_MODES: Final = [WRITE_MODE_FC16, WRITE_MODE_FC06]
DEFAULT_WRITE_MODE: Final = WRITE_MODE_FC16

# Serial params (only used when transport == "rtutcp")
DEFAULT_BAUDRATE: Final = 9600
DEFAULT_BYTESIZE: Final = 8
DEFAULT_PARITY: Final = "N"
DEFAULT_STOPBITS: Final = 1
