# Haptic stress ball

A pair of soft stress balls. Squeeze one and the other buzzes, over Wi-Fi and MQTT, even when the two are on different networks.

Each ball: Seeed XIAO ESP32-C3, FSR 402 force sensor, ERM vibration motor driven through an AO3400A MOSFET.

Firmware: MicroPython v1.29.0 for SEEED_XIAO_ESP32C3 (build 2026-08-24), from micropython.org.

## Files

Copy board files with `mpremote cp <file> :`.

**Shared by everything on the board**

| File | What it does |
|---|---|
| `hardware.py` | Pin map, FSR and battery readings, motor driver |
| `config.py` | Broker, squeeze thresholds, buzz length and strength |
| `creds.py` | Wi-Fi name, password and topic prefix. Not in git: copy `creds.example.py` |
| `me.py` | This ball's ID and its partner's. The only file that differs between balls |
| `wifi.py` | Connects with a timeout and reports why it failed |

**Programs and tests, in build order**

| File | What it does |
|---|---|
| `fsr_test.py` | Prints the FSR voltage in mV every 10 ms, to check the sensor and divider |
| `squeeze_detect.py` | Prints once per squeeze, using press and release thresholds (hysteresis) |
| `battery_test.py` | Prints battery voltage once a second, and walks through calibrating the divider |
| `motor_test.py` | Pulses and ramps the motor to check the driver circuit and find the minimum level |
| `squeeze_buzz.py` | One board, no network: squeeze and the same ball buzzes, scaled to squeeze strength |
| `mqtt_test.py` | Network check: publishes to itself and times the round trip |
| `ball.py` | The real program. Copy as `main.py` to run on boot |
| `partner.py` | Runs on your computer, not the board. Plays the other ball for testing |

Wiring, parts and the build checklist are in [WIRING.md](WIRING.md).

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
<prefix>/ball/<id>/squeeze   sequence number, not retained
<prefix>/ball/<id>/status    "online" / "offline", retained, offline is the Last Will
```

Each ball publishes to its own topics and subscribes to its partner's. The broker is public, so the prefix is what keeps other people off your topics.

## Testing one ball against the computer

`partner.py` pretends to be the other ball, so one finished circuit can be tested on its own.

1. Copy to the board: `mpremote cp hardware.py config.py creds.py me.py wifi.py ball.py :`
2. Check the network: `mpremote run mqtt_test.py` should print `PASS 5/5`.
3. Start the board: `mpremote run ball.py`, and leave that terminal open to watch it.
4. In a second terminal, on the computer: `python partner.py`.

Then check:

- Both sides report the other as online.
- Squeezing the ball prints `board squeezed #1` on the computer.
- Pressing Enter on the computer buzzes the ball.
- Quitting `partner.py` with `q` makes the board print `partner is offline` straight away.
