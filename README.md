# Haptic stress ball

A pair of soft stress balls. Squeeze one and the other buzzes, over Wi-Fi and MQTT, even when the two are on different networks.

Each ball: Seeed XIAO ESP32-C3, FSR 402 force sensor, ERM vibration motor driven through an AO3400A MOSFET.

Firmware: MicroPython v1.29.0 for SEEED_XIAO_ESP32C3 (build 2026-08-24), from micropython.org.

## Files

Copy to the board with `mpremote cp <file> :`.

| File | What it does |
|---|---|
| `squeeze_detect.py` | Prints once per squeeze, using press and release thresholds (hysteresis) |
| `hardware.py` | Pin map, FSR and battery readings, motor driver. Copy this to the board before running anything else. |
| `squeeze_buzz.py` | One board, no network: squeeze and the same ball buzzes, scaled to squeeze strength |

Wiring, parts and the build checklist are in [WIRING.md](WIRING.md).

### Bench tests (`bench/`)

Run a test from the computer with `mpremote run bench/<file>`. Imports resolve on the board, not on the computer, so copy `hardware.py` to the board first (`mpremote cp hardware.py :`). `battery_log.py` is a module your own loop imports, so copy it too (`mpremote cp bench/battery_log.py :`).

| File | What it does |
|---|---|
| `motor_test.py` | Pulses and ramps the motor to check the driver circuit and find the minimum level (`MIN_LEVEL`) |
| `battery_test.py` | Prints battery voltage once a second, and walks through calibrating the divider (`BATT_CAL`) |
| `fsr_test.py` | Prints the FSR voltage in mV every 10 ms, to check the sensor and divider |
| `fsr_cal.py` | Test 1: light, normal and hard squeezes through the plush, with suggested thresholds |
| `feel_test.py` | Test 2: nine numbered buzzes to rate motor feel through the fill |
| `reset_test.py` | Test 3: 200 motor starts from rest, logging whether the board resets |
| `noise_test.py` | Test 4: FSR readings with the motor off and pulsing |
| `battery_log.py` | Test 6: logs battery voltage once a minute to `battery_log.csv` |

The PCB is a KiCad project in `hardware/pcb/` (JLCPCB, rev A), with a one-layer milled variant in `hardware/pcb-1layer/`. CLAUDE.md has the design notes.

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install mpremote
```
