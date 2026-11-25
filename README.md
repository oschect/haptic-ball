# Haptic stress ball

A pair of soft stress balls. Squeeze one and the other buzzes, over Wi-Fi and MQTT, even when the two are on different networks.

Each ball: Seeed XIAO ESP32-C3, FSR 402 force sensor, ERM vibration motor driven through an AO3400A MOSFET.

Firmware: MicroPython v1.29.0 for SEEED_XIAO_ESP32C3 (build 2026-08-24), from micropython.org.

## Files

Copy to the board with `mpremote cp <file> :`.

| File | What it does |
|---|---|
| `fsr_test.py` | Prints the FSR voltage in mV every 10 ms, to check the sensor and divider |
| `squeeze_detect.py` | Prints once per squeeze, using press and release thresholds (hysteresis) |
| `hardware.py` | Pin map, FSR and battery readings, motor driver. Copy this to the board before the scripts below. |
| `battery_test.py` | Prints battery voltage once a second, and walks through calibrating the divider |
| `motor_test.py` | Pulses and ramps the motor to check the driver circuit and find the minimum level |
| `squeeze_buzz.py` | One board, no network: squeeze and the same ball buzzes, scaled to squeeze strength |

Wiring, parts and the build checklist are in [WIRING.md](WIRING.md).

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install mpremote
```
