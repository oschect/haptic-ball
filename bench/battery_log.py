# Test 6: battery life logger. Use it from inside your own MQTT loop:
#
#     from battery_log import BatteryLog
#     log = BatteryLog()
#     while True:
#         ...your loop...
#         log.tick()
#
# Appends minutes-since-boot and battery voltage to battery_log.csv once a
# minute. It appends rather than overwrites, and marks each boot, because
# plugging USB back in to read the log restarts main.py.
# Needs FIXED_SUPPLY_V = None and the divider calibrated (bench/battery_test.py).

import time
from hardware import battery_v


class BatteryLog:
    def __init__(self, path="battery_log.csv", every_s=60):
        self.path = path
        self.every_ms = every_s * 1000
        self.t0 = time.ticks_ms()
        self.last = None
        with open(path, "a") as f:
            f.write("# new run\nminutes,volts\n")

    def tick(self):
        now = time.ticks_ms()
        if self.last is None or time.ticks_diff(now, self.last) >= self.every_ms:
            self.last = now
            minutes = time.ticks_diff(now, self.t0) / 60000
            with open(self.path, "a") as f:
                f.write("%.1f,%.3f\n" % (minutes, battery_v()))
