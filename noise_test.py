# Test 4: FSR noise while the motor runs.
# Reads A1 for 30 s while pulsing the motor (300 ms on, 700 ms off) and
# compares readings with the motor off against readings with it on.
# Run once hands off, once holding a steady light squeeze.
#
# Single ADC samples, no averaging, so short spikes aren't hidden.
# The 50 ms after each switch-off count as "on", since that's when the
# motor's coil kicks back.

import time
from hardware import Motor, fsr_mv

RUN_S = 30
ON_MS = 300
OFF_MS = 700
SETTLE_MS = 50
RELEASE_MV = 300   # use your value from Test 1


class Stats:
    def __init__(self):
        self.n, self.total, self.lo, self.hi = 0, 0, 99999, 0

    def add(self, v):
        self.n += 1
        self.total += v
        self.lo = min(self.lo, v)
        self.hi = max(self.hi, v)

    def avg(self):
        return self.total / self.n if self.n else 0


m = Motor()
off, on = Stats(), Stats()
print("Hands as instructed. Starting in 3 s.")
time.sleep(3)

start = time.ticks_ms()
switched = start
motor = False
last_off = time.ticks_add(start, -1000)
while time.ticks_diff(time.ticks_ms(), start) < RUN_S * 1000:
    now = time.ticks_ms()
    t = time.ticks_diff(now, switched)
    if not motor and t >= OFF_MS:
        m.set(1.0)
        motor, switched = True, time.ticks_ms()
    elif motor and t >= ON_MS:
        m.off()
        motor, switched = False, time.ticks_ms()
        last_off = switched
    v = fsr_mv(1)
    if motor or time.ticks_diff(time.ticks_ms(), last_off) < SETTLE_MS:
        on.add(v)
    else:
        off.add(v)
    time.sleep_ms(2)
m.off()

base = off.avg()
shift = max(abs(on.hi - base), abs(on.lo - base))
print()
print("--- summary for the test plan ---")
print("motor off: avg %d mV, range %d to %d (%d samples)" % (base, off.lo, off.hi, off.n))
print("motor on:  range %d to %d mV (%d samples)" % (on.lo, on.hi, on.n))
print("largest shift with motor on: %d mV" % shift)
print("crossed RELEASE_MV (%d)? %s  (only matters for the hands-off run)" % (RELEASE_MV, "YES" if max(on.hi, off.hi) > RELEASE_MV else "no"))
print("shift under 50 mV: %s" % ("PASS" if shift < 50 else "FAIL"))
