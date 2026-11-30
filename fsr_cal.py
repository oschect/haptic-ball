# Test 1: FSR through the plush.
# Hands off, then 5 light, 5 normal and 5 hard squeezes. Prints the peak of
# each squeeze, a summary to copy into the test plan, and suggested thresholds.
# Re-run once per R_FSR value.

import time
from hardware import fsr_mv

SQUEEZES = 5
PHASE_TIMEOUT_S = 40


def countdown(msg, s=3):
    print(msg)
    for i in range(s, 0, -1):
        print("  ", i)
        time.sleep(1)


def hands_off(seconds=5):
    countdown("Phase 1: hands off the plush.")
    total, n, hi = 0, 0, 0
    end = time.ticks_add(time.ticks_ms(), seconds * 1000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        v = fsr_mv(4)
        total += v
        n += 1
        hi = max(hi, v)
        time.sleep_ms(10)
    return total / n, hi


def squeezes(label, detect_mv, release_mv):
    countdown("Next: %d %s squeezes. Squeeze, let go fully, repeat." % (SQUEEZES, label))
    peaks, pressed, peak = [], False, 0
    end = time.ticks_add(time.ticks_ms(), PHASE_TIMEOUT_S * 1000)
    while len(peaks) < SQUEEZES and time.ticks_diff(end, time.ticks_ms()) > 0:
        v = fsr_mv(4)
        if not pressed and v > detect_mv:
            pressed, peak = True, v
        elif pressed:
            peak = max(peak, v)
            if v < release_mv:
                peaks.append(peak)
                print("   %s %d: %d mV" % (label, len(peaks), peak))
                pressed = False
        time.sleep_ms(10)
    if len(peaks) < SQUEEZES:
        print("   only %d of %d registered. Too weak to see through the plush?" % (len(peaks), SQUEEZES))
    return peaks


base_avg, base_max = hands_off()
print("   baseline avg %d mV, max %d mV" % (base_avg, base_max))
# Detection levels sit just above the hands-off noise, so even weak squeezes show up
release = base_max + 40
detect = base_max + 110

results = {}
for label in ("light", "normal", "hard"):
    results[label] = squeezes(label, detect, release)

print()
print("--- summary for the test plan ---")
print("baseline max: %d mV" % base_max)
for label in ("light", "normal", "hard"):
    p = results[label]
    if p:
        print("%-6s min %4d  avg %4d  max %4d mV" % (label, min(p), sum(p) / len(p), max(p)))
    else:
        print("%-6s none registered" % label)

light = results["light"]
hard = results["hard"]
ok_base = base_max < 100
ok_light = bool(light) and min(light) >= 600
ok_hard = bool(hard) and max(hard) < 2500
print()
print("baseline under 100 mV:     ", "PASS" if ok_base else "FAIL")
print("light squeezes >= 600 mV:  ", "PASS" if ok_light else "FAIL (try a bigger R_FSR)")
print("hard squeezes < 2500 mV:   ", "PASS" if ok_hard else "FAIL (try a smaller R_FSR)")
if len(light) < SQUEEZES:
    print("note: only %d of %d light squeezes registered. If you did all %d, they're too weak to see: try a bigger R_FSR." % (len(light), SQUEEZES, SQUEEZES))

if light:
    press = max(base_max + 150, int(min(light) * 0.5))
    rel = max(base_max + 50, press // 2)
    print()
    print("suggested PRESS_MV = %d, RELEASE_MV = %d" % (press, rel))
    if press > min(light) * 0.8:
        print("warning: light squeezes sit close to the threshold. A bigger R_FSR gives more margin.")
