# Networked Haptic Plushies

Two plushies that let people feel each other squeeze. Squeeze one and the other buzzes, as hard as you squeezed, over Wi-Fi and MQTT even when the two are on different networks.

This build puts the electronics inside two 3.5" Squishmallows behind the zipper, but nothing about the design depends on that: the same board fits in a stress ball or any other squeezable object with room for a small board and a coin motor.

<!-- TODO: photo or GIF of the finished pair here -->

```mermaid
flowchart LR
    A[FSR 402<br>force sensor] --> B[XIAO ESP32-C3<br>plush A]
    B -- "squeeze: seq, strength" --> C((MQTT broker))
    C --> D[XIAO ESP32-C3<br>plush B]
    D --> E[MOSFET driver] --> F[ERM motor]
```

The link runs both ways: each plush has a sensor and a motor.

## Hardware

Each plush has:

- Seeed XIAO ESP32-C3: Wi-Fi, a LiPo charger, and small enough to hide in a 3.5" plush
- FSR 402 force-sensing resistor in a 10 kΩ divider, read by the ADC
- ERM coin vibration motor, switched low-side by an AO3400A MOSFET with a Schottky flyback diode
- Optional LiPo battery with a power switch and a voltage divider so the firmware can read the battery level

Firmware is MicroPython v1.29.0 for SEEED_XIAO_ESP32C3 (build 2026-08-24), from micropython.org.

## Design decisions

- **Squeeze detection with hysteresis.** A squeeze starts above 600 mV and has to drop below 300 mV before the next one counts, so one squeeze never fires twice while the reading wobbles around a single threshold. The thresholds came from bench tests (`bench/fsr_cal.py`) and get retuned once the sensor is inside the fill, since the stuffing between cloth and sensor changes the readings more than the resistor value does.
- **Squeeze strength is sent, not just the event.** The sender maps the reading to a 0 to 1 level and the receiver drives the motor PWM at that level, so a light squeeze gives a light buzz.
- **The loop never blocks on the network.** Reconnects happen on a timer with a connect timeout, so the sensor and motor keep working while Wi-Fi is down. Each message carries a sequence number, so the receiver can spot dropped messages and reboots.
- **Ignoring the sensor while the motor runs.** Motor vibration and brush noise show up on the FSR, so the firmware stops reading it during a buzz and for a short blanking time after.
- **Gate resistor and pulldown on the MOSFET.** The pulldown keeps the motor off while the pin floats during boot; the series resistor limits the current spike when the gate charges.
- **Motor supply jumper.** The motor can run from the 3.3 V regulator (USB build) or the switched battery (battery build), picked by a 3-pad solder jumper. A 2-pad version would have connected the charger's 4.2 V to the 3.3 V rail, which can kill the ESP32-C3.
- **A battery divider that barely drains the battery.** 220 kΩ + 220 kΩ draws about 10 µA. A 100 nF capacitor on the ADC pin gives the ADC a low-impedance source to sample from.

## PCB

Three boards, all designed in KiCad. All are in `hardware/`.

| Board | Folder | What it is |
|---|---|---|
| Rev A | `hardware/pcb/` | 36 × 24 mm, 2-layer, for JLCPCB fabrication and assembly. Battery or USB build. Most passives sit under the XIAO, in the gap its header spacer leaves. |
| Rev M2 | `hardware/pcb-1layer/` | Single-sided version for the campus PCB mill. |
| Rev U1 | `hardware/pcb-usb/` | Simplified USB-only milled board. Fully routed, DRC clean. |

The milled boards were shaped by what went wrong on the first two milling runs: copper close to the board edge tore up, and the 0.4 mm gaps left no margin for tool wobble. Later revisions keep copper 1.5 mm from the edge, use 0.6 mm clearance, and use wide traces and large pads so they survive the cutter.

The printed case for the USB-only board is in `enclosure/` (OpenSCAD). Its fit was checked by intersecting the case with a 3D export of the board from KiCad.

`CLAUDE.md` has the full design notes: netlist, placement, routing rules and milling lessons. It is also the instructions file for Claude Code, which I used as an assistant on this project.

## Status

- Firmware: two-way squeeze relay with strength, reconnect handling and a computer stand-in for testing (`partner.py`).
- PCB: rev A routed, DRC clean, not ordered yet. USB-only board milled and routed.
- Next: retune the squeeze thresholds with the sensor inside the plush, assemble the second unit, and order rev A.

## Files

The code calls each plush a "ball" (`ball.py`, the `ball/<id>` topics), from when the plan was stress balls.

Copy board files with `mpremote cp <file> :`.

**Shared by everything on the board**

| File | What it does |
|---|---|
| `hardware.py` | Pin map, FSR and battery readings, motor driver, squeeze thresholds |
| `config.py` | Broker, timing, buzz length and strength |
| `creds.py` | Wi-Fi name, password and topic prefix. Not in git: copy `creds.example.py` |
| `me.py` | This plush's ID and its partner's. The only file that differs between the two |
| `wifi.py` | Connects with a timeout, reports why it failed, keeps the radio awake |

**Programs, in build order**

| File | What it does |
|---|---|
| `squeeze_detect.py` | Prints once per squeeze, using press and release thresholds (hysteresis) |
| `squeeze_buzz.py` | One board, no network: squeeze and the same plush buzzes, scaled to squeeze strength |
| `mqtt_test.py` | Network check: publishes to itself and times the round trip |
| `ball.py` | The real program. Copy as `main.py` to run on boot |
| `partner.py` | Runs on your computer, not the board. Plays the other plush for testing |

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

## Setup

On your computer:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Credentials, once per board:

1. Copy `creds.example.py` to `creds.py` and fill in the Wi-Fi name and password. The ESP32-C3 only does 2.4 GHz.
2. Make a prefix in the board's REPL with `import os, binascii; binascii.hexlify(os.urandom(4))` and set `PREFIX = "sqz-<result>"`. Both plushies use the same prefix.

## Topics

```
<prefix>/ball/<id>/squeeze   "<seq>:<level>", e.g. "12:0.65", not retained
<prefix>/ball/<id>/status    "online" / "offline", retained, offline is the Last Will
```

Each plush publishes to its own topics and subscribes to its partner's. The broker is public, so the prefix is what keeps other people off your topics.

`seq` counts up from 1 at every boot, so the receiver can spot missed messages and restarts. `level` is the squeeze strength from 0 to 1, and the partner buzzes that hard. A bare number with no level buzzes at `BUZZ_LEVEL`.

## Testing one plush against the computer

`partner.py` pretends to be the other plush, so one finished circuit can be tested on its own.

1. Copy to the board: `mpremote cp hardware.py config.py creds.py me.py wifi.py ball.py :`
2. Check the network: `mpremote run mqtt_test.py` should print `PASS 5/5`.
3. Start the board: `mpremote run ball.py`, and leave that terminal open to watch it.
4. In a second terminal, on the computer: `python partner.py`.

Then check:

- Both sides report the other as online.
- Squeezing the plush prints `board squeezed #1` and its strength on the computer.
- Pressing Enter on the computer buzzes the plush. Type a level first (`0.4` then Enter) for a softer buzz.
- Quitting `partner.py` with `q` makes the board print `partner is offline` straight away.

For a demo without the computer attached to the board, copy `ball.py` as `main.py` (`mpremote cp ball.py :main.py`) and power the board from any USB supply.

## License

MIT, see [LICENSE](LICENSE). The vendored Seeed XIAO KiCad symbol and footprint in `hardware/*/lib/` come from Seeed's OPL library.
