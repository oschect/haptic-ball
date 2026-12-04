# Haptic stress ball

A pair of soft stress balls. Squeeze one and the other buzzes, over Wi-Fi and MQTT, even when the two are on different networks.

Each ball: Seeed XIAO ESP32-C3, FSR 402 force sensor, ERM vibration motor driven through an AO3400A MOSFET.

Firmware: MicroPython v1.29.0 for SEEED_XIAO_ESP32C3 (build 2026-08-24), from micropython.org.

## Files

Copy board files with `mpremote cp <file> :`.

**Shared by everything on the board**

| File | What it does |
|---|---|
| `hardware.py` | Pin map, FSR and battery readings, motor driver, squeeze thresholds |
| `config.py` | Broker, timing, buzz length and strength |
| `creds.py` | Wi-Fi name, password and topic prefix. Not in git: copy `creds.example.py` |
| `me.py` | This ball's ID and its partner's. The only file that differs between balls |
| `wifi.py` | Connects with a timeout, reports why it failed, keeps the radio awake |

**Programs, in build order**

| File | What it does |
|---|---|
| `squeeze_detect.py` | Prints once per squeeze, using press and release thresholds (hysteresis) |
| `squeeze_buzz.py` | One board, no network: squeeze and the same ball buzzes, scaled to squeeze strength |
| `mqtt_test.py` | Network check: publishes to itself and times the round trip |
| `ball.py` | The real program. Copy as `main.py` to run on boot |
| `partner.py` | Runs on your computer, not the board. Plays the other ball for testing |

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

The PCB is a KiCad project in `hardware/pcb/` (JLCPCB, rev A), with milled variants in `hardware/pcb-1layer/` and `hardware/pcb-usb/` (USB-only). The case is in `enclosure/`. CLAUDE.md has the design notes.

## Setup

On your computer:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Credentials, once per board:

1. Copy `creds.example.py` to `creds.py` and fill in the Wi-Fi name and password. The ESP32-C3 only does 2.4 GHz.
2. Make a prefix in the board's REPL with `import os, binascii; binascii.hexlify(os.urandom(4))` and set `PREFIX = "sqz-<result>"`. Both balls use the same prefix.

## Topics

```
<prefix>/ball/<id>/squeeze   "<seq>:<level>", e.g. "12:0.65", not retained
<prefix>/ball/<id>/status    "online" / "offline", retained, offline is the Last Will
```

Each ball publishes to its own topics and subscribes to its partner's. The broker is public, so the prefix is what keeps other people off your topics.

`seq` counts up from 1 at every boot, so the receiver can spot missed messages and restarts. `level` is the squeeze strength from 0 to 1, and the partner buzzes that hard. A bare number with no level buzzes at `BUZZ_LEVEL`.

## Testing one ball against the computer

`partner.py` pretends to be the other ball, so one finished circuit can be tested on its own.

1. Copy to the board: `mpremote cp hardware.py config.py creds.py me.py wifi.py ball.py :`
2. Check the network: `mpremote run mqtt_test.py` should print `PASS 5/5`.
3. Start the board: `mpremote run ball.py`, and leave that terminal open to watch it.
4. In a second terminal, on the computer: `python partner.py`.

Then check:

- Both sides report the other as online.
- Squeezing the ball prints `board squeezed #1` and its strength on the computer.
- Pressing Enter on the computer buzzes the ball. Type a level first (`0.4` then Enter) for a softer buzz.
- Quitting `partner.py` with `q` makes the board print `partner is offline` straight away.

For a demo without the computer attached to the board, copy `ball.py` as `main.py` (`mpremote cp ball.py :main.py`) and power the board from any USB supply.
