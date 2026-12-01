# Wiring: one ball, prototype build

Everything here is per ball. Build one, get it passing all the checks, then build the second.

## Parts

| Ref | Part | Why this one |
|---|---|---|
| U1 | Seeed XIAO ESP32-C3 | Wi-Fi, onboard LiPo charger, BAT pads underneath |
| BT1 | Adafruit 1578 LiPo, 3.7 V 500 mAh, 29 x 36 x 4.75 mm, built-in protection (PCM) | The XIAO charges at about 380 mA. 380 / 500 = 0.76C, inside the usual 1C limit. A 350 mAh cell would be charged above 1C. |
| SW1 | Same Sky SLW-121586-5A-D slide switch, 0.5 A (DigiKey.ca) | Wi-Fi transmit peaks near 285 mA, plus about 100 mA of motor. Common mini switches like the EG1218 are only rated 200 mA. |
| Q1 | AO3400A N-MOSFET on SOT-23 adapter | Fully on with a 3.3 V gate, so it runs cool |
| D1 | 1N5819 Schottky | Catches the voltage spike when the motor switches off |
| R3 | 100 Ω | Gate resistor, limits the current spike from the GPIO when the gate charges |
| R4 | 100 kΩ | Gate pulldown, keeps the motor off while the pin floats during boot |
| R1, R2 | 220 kΩ, 220 kΩ | Battery divider. Draws about 10 µA. |
| C1 | 100 nF ceramic | On the ADC pin. The divider is high-impedance, so this gives the ADC a stable charge to sample. |
| C2 | 100 nF ceramic (optional) | Across the motor, cuts electrical noise from the brushes |
| M1 | Vybronics ERM, 10 or 12 mm | Already have |
| R_FSR | FSR 402 + its divider resistor | Already wired, on GPIO3 |
| | JST-PH 2-pin pigtail | So the battery unplugs instead of being soldered in |

## Pin map

| XIAO pin | GPIO | Goes to | Notes |
|---|---|---|---|
| D1 / A1 | 3 | FSR divider | ADC1. Already wired. |
| D2 / A2 | 4 | R1/R2 midpoint + C1 | ADC1 |
| D10 | 10 | R3 to Q1 gate | Plain GPIO, PWM capable |
| BAT+ pad | | SW1 output (VBAT_SW) | Underside |
| BAT- pad | | Battery -, common ground | Underside |
| GND pin | | FSR divider, R2, C1, R4, Q1 source | |
| 3V3 pin | | FSR divider top | |

Pins ruled out, and why:
- **D0 / GPIO2, D8 / GPIO8, D9 / GPIO9**: strapping pins. Their state at reset picks the boot mode, so a pull resistor or motor driver on them can stop the board booting.
- **D3 / GPIO5**: its ADC (ADC2) is shared with Wi-Fi and gives bad readings once Wi-Fi is on.
- **D6 / GPIO21**: UART TX, which prints boot messages at reset. A motor on it would twitch every boot.

## Schematic

```
                         VBAT_SW  (switched battery, 3.3 to 4.2 V)
 BT1 + ──── SW1 ────┬─────────────┬─────────────┬────────── XIAO BAT+ pad
                    │             │             │
                    │          ┌──┴──┐         R1 220k
                    │       D1 │ ▲   │ M1       │
                    │   1N5819 │ │   │ motor    ├────┬───── D2 / GPIO4
                    │  (band   │ │   │          │    │
                    │   at top)└──┬──┘         R2   C1
                    │             │           220k  100n
                    │             │ drain       │    │
                    │          ┌──┴──┐          │    │
 D10 / GPIO10 ── R3 100Ω ──┬──┤ Q1  │          │    │
                           │   │AO3400A        │    │
                          R4   └──┬──┘          │    │
                         100k     │ source      │    │
                           │      │             │    │
 BT1 - ────────────────────┴──────┴─────────────┴────┴──── GND / XIAO BAT- pad
```

Read it as three branches hanging off VBAT_SW:

1. **Motor branch.** VBAT_SW, motor, MOSFET drain to source, ground. The MOSFET is the switch on the ground side ("low-side"). The diode sits across the motor, pointing back toward VBAT_SW (band/cathode on the VBAT_SW side). In normal running it is reverse biased and does nothing. When the MOSFET turns off, the motor's coil tries to keep current flowing, and the diode gives that current a loop instead of letting it spike the drain voltage.
2. **Sense branch.** VBAT_SW, R1, midpoint to GPIO4, R2, ground. Half the battery voltage reaches the pin, so 4.2 V full reads as 2.1 V, inside the ADC's range.
3. **Board supply.** VBAT_SW into the BAT+ pad.

The motor is powered from VBAT_SW and not the 3V3 pin. Motor start-up current would otherwise go through the XIAO's regulator, and a dip there resets the board. Because VBAT_SW swings from 4.2 to 3.3 V, `hardware.py` reads the battery and scales the PWM duty so the motor never sees more than its rated voltage on average.

## Things to know about this layout

- **The switch cuts charging.** SW1 sits between the cell and the BAT+ pad, so with the switch off the charger can't reach the battery. Turn it on to charge. Fine for a prototype; a later version could put the switch somewhere else.
- **Divider and motor are after the switch.** Off means truly off, with no 10 µA leak through R1/R2.
- **Check the JST polarity.** JST-PH batteries from different sellers don't agree on which pin is +. Check the red wire with a multimeter before you plug into anything.
- **Bench testing without the battery:** jumper VBAT_SW to the 3V3 pin. The divider then reads 3.3 V and the motor duty scales to match. Remove the jumper before you connect the battery.

## Build order and checks

Do them in order. Each check catches a different mistake before it can damage something.

1. **Gate and motor branch, powered from 3V3 (jumper, no battery).**
   - Before power: continuity check that source is on ground and the diode band faces VBAT_SW.
   - Power by USB and run `bench/motor_test.py`. The motor must stay still until the script starts.
2. **Divider.** Add R1, R2, C1. Run `bench/battery_test.py`. It should read close to 3.3 V on the jumper.
3. **Battery and switch.** Remove the jumper. Check the battery polarity with the meter, then solder SW1 and the JST pigtail to the BAT pads. Switch off, plug in the battery, switch on.
   - Calibrate: compare `bench/battery_test.py` with your meter at VBAT_SW, set `BATT_CAL` in `hardware.py`.
   - Unplug USB. The board should keep running, so it's now on battery.
   - Plug USB back in. The charge LED should light while the battery is below full.
4. **Motor on battery.** Run `bench/motor_test.py` unplugged from USB (run it with `mpremote run bench/motor_test.py` and then unplug, or copy it as `main.py` temporarily with `mpremote cp bench/motor_test.py :main.py`). Note the level where the motor stops in step 2 and set `MIN_LEVEL`.
5. **Full chain.** Run `squeeze_buzz.py`. A light squeeze should give a soft buzz, a hard squeeze a strong one.

If the board resets the moment the motor starts in step 4, the battery is sagging or there is resistance in the ground wiring. Check that the motor ground and the XIAO ground meet at one point close to the BAT- pad, with short, thick wires.

## Safety

- The battery only lives in the rigid pod, never in the foam. A bent or punctured LiPo can swell or catch fire.
- Insulate the BAT pads and switch terminals with heat-shrink or Kapton tape so nothing in the pod can short them.
- Don't charge it unattended until you have watched a full charge cycle and checked the cell stays cool.
