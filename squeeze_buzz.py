# One board, no network: squeeze the FSR and the same ball buzzes,
# harder for a harder squeeze. Proves the full hardware chain before
# MQTT sits in the middle of it.
#
# The buzz is non-blocking: the loop records when the buzz should end
# and keeps reading the FSR meanwhile. The networked version needs the
# same structure, because it also has to check for MQTT messages.

import time
from hardware import Motor, fsr_mv, MIN_LEVEL

PRESS_MV = 400     # same thresholds as squeeze_detect.py
RELEASE_MV = 200
HARD_MV = 2000     # squeeze this hard (or more) gives full strength
BUZZ_MS = 250
SUPPLY_CHECK_MS = 10_000

m = Motor()
armed = True
buzz_end = None
last_supply = time.ticks_ms()


def strength(mv):
    frac = (mv - PRESS_MV) / (HARD_MV - PRESS_MV)
    frac = max(0.0, min(1.0, frac))
    return MIN_LEVEL + frac * (1.0 - MIN_LEVEL)


while True:
    now = time.ticks_ms()
    mv = fsr_mv()

    if armed and mv > PRESS_MV:
        # Short wait so the reading reflects the squeeze, not its first edge
        time.sleep_ms(30)
        mv = max(mv, fsr_mv())
        level = strength(mv)
        print("SQUEEZE {:.0f} mV -> level {:.2f}".format(mv, level))
        m.set(level)
        buzz_end = time.ticks_add(time.ticks_ms(), BUZZ_MS)
        armed = False
    elif not armed and mv < RELEASE_MV:
        armed = True

    if buzz_end is not None and time.ticks_diff(now, buzz_end) >= 0:
        m.off()
        buzz_end = None

    # Battery voltage drifts as it drains; rescale the motor duty now and then
    if buzz_end is None and time.ticks_diff(now, last_supply) > SUPPLY_CHECK_MS:
        m.update_supply()
        last_supply = now

    time.sleep_ms(10)
