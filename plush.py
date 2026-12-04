# Networked plush: squeeze this one and the other one buzzes.
#
# Same loop as squeeze_buzz.py, with MQTT in the middle: a squeeze is
# published instead of buzzing locally, and a message from the other plush
# starts the buzz. Nothing in the loop blocks for long, so the FSR is read
# every pass whether the network is up or not.
#
# To run at power-up without a computer, copy it to the board as main.py:
#   mpremote cp plush.py :main.py
# For the second plush, swap DEVICE_ID and PEER_ID.

import time
from hardware import Motor, fsr_mv, strength, PRESS_MV, RELEASE_MV
from link import Link

DEVICE_ID = "a"
PEER_ID = "b"

BUZZ_MS = 250
COOLDOWN_MS = 1000   # ignore incoming squeezes this soon after the last buzz started

m = Motor()
armed = True
buzz_end = None
last_buzz = time.ticks_add(time.ticks_ms(), -COOLDOWN_MS)


def on_level(level):
    # Runs inside link.service() when the other plush sends a squeeze.
    # Keep it short: start the buzz and note when to stop it.
    global buzz_end, last_buzz
    now = time.ticks_ms()
    if time.ticks_diff(now, last_buzz) < COOLDOWN_MS:
        return
    print("BUZZ level {:.2f}".format(level))
    m.set(level)
    buzz_end = time.ticks_add(now, BUZZ_MS)
    last_buzz = now


link = Link(DEVICE_ID, PEER_ID, on_level)
print("plush", DEVICE_ID, "starting")

while True:
    now = time.ticks_ms()
    mv = fsr_mv()

    if armed and mv > PRESS_MV:
        time.sleep_ms(30)            # let the squeeze build before measuring it
        mv = max(mv, fsr_mv())
        level = strength(mv)
        sent = link.send(level)
        print("SQUEEZE {:.0f} mV -> {:.2f} {}".format(mv, level, "sent" if sent else "(link down)"))
        armed = False
    elif not armed and mv < RELEASE_MV:
        armed = True

    if buzz_end is not None and time.ticks_diff(now, buzz_end) >= 0:
        m.off()
        buzz_end = None

    # Reconnecting can take a few seconds. Never start it mid-buzz, or the
    # motor would stay on until it finished.
    if buzz_end is None:
        link.service()

    time.sleep_ms(10)
