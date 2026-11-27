# Bench test for the motor circuit. No Wi-Fi involved, so any problem
# here is in the wiring or the constants in hardware.py.
#
# Watch for:
#   - the motor staying still at boot (the 100k gate pulldown is working)
#   - three clean pulses
#   - the level in step 2 where it stops buzzing -> MIN_LEVEL in hardware.py
#   - the board resetting when the motor starts (supply problem, see WIRING.md)

import time
from hardware import Motor, MOTOR_RATED_V

m = Motor()
print("supply {:.2f} V, rated {:.1f} V, max duty {:.0f}%".format(
    m.supply_v, MOTOR_RATED_V, m.max_duty * 100))

print("1. three pulses")
for _ in range(3):
    m.buzz(150)
    time.sleep_ms(250)
time.sleep(1)

print("2. ramp down, note where it stops")
m.set(1.0)
level = 1.0
while level > 0.05:
    m.set(level)
    print("   level {:.2f}".format(level))
    time.sleep_ms(700)
    level -= 0.05
m.off()
time.sleep(1)

print("3. start from rest at each level (no kick would fail low ones)")
for level in (0.3, 0.5, 0.7, 1.0):
    print("   level {:.1f}".format(level))
    m.buzz(400, level)
    time.sleep_ms(400)

print("done")
