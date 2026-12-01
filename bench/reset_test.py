# Test 3: motor start resets.
# Starts the motor from rest at full strength 200 times. Progress is saved to
# reset_test.txt every 20 starts, so if the board resets mid-run, the next run
# reports how far it got.

import time
import machine
from hardware import Motor

STARTS = 200
ON_MS = 150
OFF_MS = 150
LOG = "reset_test.txt"


def save(text):
    with open(LOG, "w") as f:
        f.write(text)


try:
    with open(LOG) as f:
        prev = f.read().strip()
    if prev and prev not in ("done", "running"):
        print("Last run stopped after %s starts: the board reset. That's a FAIL." % prev)
    elif prev == "running":
        print("Last run stopped before 20 starts: the board reset. That's a FAIL.")
except OSError:
    pass

print("Reset cause this boot:", machine.reset_cause())
save("running")
m = Motor()
print("supply %.2f V. Starting %d motor starts." % (m.supply_v, STARTS))

for i in range(1, STARTS + 1):
    m.buzz(ON_MS, 1.0)  # each start from rest gets the full kick
    time.sleep_ms(OFF_MS)
    if i % 20 == 0:
        print(i, "starts")
        save(str(i))

save("done")
print("PASS: %d starts, no reset" % STARTS)
