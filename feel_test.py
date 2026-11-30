# Test 2: motor feel through the fill.
# Plays nine numbered buzzes (three levels x three lengths) with a pause after
# each so you can rate it 1 to 5. Re-run for the second motor.

import time
from hardware import Motor

LEVELS = (0.5, 0.75, 1.0)
LENGTHS_MS = (150, 300, 600)

m = Motor()
print("supply %.2f V, max duty %d%%" % (m.supply_v, m.max_duty * 100))
print("Hold the plush the way you would in use. Starting in 3 s.")
time.sleep(3)

n = 0
for level in LEVELS:
    for ms in LENGTHS_MS:
        n += 1
        print("Buzz %d: level %.2f, %d ms" % (n, level, ms))
        time.sleep(1.5)
        m.buzz(ms, level)
        time.sleep(3)  # time to rate it

print("Done. Run it again to repeat any you weren't sure about.")
