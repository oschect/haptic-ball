# Prints the battery voltage once a second.
#
# Calibrating (do this once per board):
#   1. Set BATT_CAL = 1.0 in hardware.py
#   2. Run this and note the printed voltage
#   3. Measure the battery at the switch output with a multimeter
#   4. Set BATT_CAL = multimeter / printed, copy hardware.py back, rerun
#
# The two 220k resistors and the ESP32 ADC are each a few percent off,
# which is why the calibration step exists.

import time
from hardware import battery_v, BATT_FULL_V, BATT_LOW_V

while True:
    v = battery_v()
    if v > BATT_FULL_V - 0.05:
        note = "full"
    elif v < BATT_LOW_V:
        note = "LOW, charge it"
    else:
        note = ""
    print("battery {:.3f} V {}".format(v, note))
    time.sleep(1)
