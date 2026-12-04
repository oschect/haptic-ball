# Pin map and drivers for one ball. Every other script imports from here,
# so a pin change only has to happen in one place.
#
# XIAO ESP32-C3 pin choices (see WIRING.md for the reasoning):
#   FSR     -> D1 / GPIO3  (A1, ADC1)
#   Battery -> D2 / GPIO4  (A2, ADC1) through a 220k/220k divider
#   Motor   -> D10 / GPIO10 (PWM into the AO3400A gate)

from machine import ADC, Pin, PWM
import time

FSR_PIN = 3
BATT_PIN = 4
MOTOR_PIN = 10

# Battery sense
DIVIDER_RATIO = 2.0   # (R1 + R2) / R2 with two 220k resistors
BATT_CAL = 1.0        # multimeter reading / battery_v() reading; set it with bench/battery_test.py
BATT_FULL_V = 4.2
BATT_LOW_V = 3.5      # below this the XIAO's 3.3 V regulator starts to drop out

# USB-only prototype: the motor rail is fed from the 3V3 pin and the battery
# divider isn't fitted, so GPIO4 floats and battery_v() reads noise.
# Set this to None once the battery, switch and divider are in.
FIXED_SUPPLY_V = 3.3

# Motor
MOTOR_RATED_V = 3.0   # CHECK the Vybronics datasheet for your motor and change this
PWM_FREQ = 20000      # above hearing range, so the motor doesn't whine
KICK_MS = 30          # full rated voltage for this long to get the motor spinning
MIN_LEVEL = 0.3       # lowest level that keeps it spinning; find it with bench/motor_test.py

# Squeeze thresholds on the FSR divider. Placeholders from bench Test 1;
# retune with bench/fsr_cal.py once the FSR is inside the plush.
PRESS_MV = 600        # a squeeze starts above this
RELEASE_MV = 300      # and must drop below this before the next one counts
HARD_MV = 2400        # this hard or more gives full strength

fsr_adc = ADC(Pin(FSR_PIN), atten=ADC.ATTN_11DB)
batt_adc = ADC(Pin(BATT_PIN), atten=ADC.ATTN_11DB)


def _avg_uv(adc, n):
    total = 0
    for _ in range(n):
        total += adc.read_uv()
    return total / n


def fsr_mv(n=8):
    return _avg_uv(fsr_adc, n) / 1000


def strength(mv):
    """Squeeze reading in mV to a motor level, MIN_LEVEL at PRESS_MV up to 1 at HARD_MV."""
    frac = (mv - PRESS_MV) / (HARD_MV - PRESS_MV)
    frac = max(0.0, min(1.0, frac))
    return MIN_LEVEL + frac * (1.0 - MIN_LEVEL)


def battery_v(n=16):
    return _avg_uv(batt_adc, n) / 1_000_000 * DIVIDER_RATIO * BATT_CAL


class Motor:
    """ERM motor on a low-side MOSFET.

    Levels go from 0 to 1, where 1 means the motor's rated voltage.
    The supply is the battery (3.3 to 4.2 V), so the PWM duty is scaled
    by MOTOR_RATED_V / supply to keep the average voltage at or below
    the rating whatever the charge level.
    """

    def __init__(self, pin=MOTOR_PIN):
        self.pwm = PWM(Pin(pin), freq=PWM_FREQ, duty_u16=0)
        self.level = 0.0
        self.max_duty = 0.0
        self.update_supply()

    def update_supply(self, v=None):
        if v is None:
            v = FIXED_SUPPLY_V if FIXED_SUPPLY_V else battery_v()
        if v < 2.5:
            # Reading makes no sense (sense line not wired?). Assume a
            # full battery, the worst case for over-driving the motor.
            v = BATT_FULL_V
        self.supply_v = v
        self.max_duty = min(1.0, MOTOR_RATED_V / v)
        return v

    def _write(self, level):
        self.pwm.duty_u16(int(level * self.max_duty * 65535))

    def set(self, level):
        level = max(0.0, min(1.0, level))
        if level > 0 and self.level == 0:
            # A stopped ERM needs more than its running voltage to start.
            self._write(1.0)
            time.sleep_ms(KICK_MS)
        self._write(level)
        self.level = level

    def off(self):
        self.pwm.duty_u16(0)
        self.level = 0.0

    def buzz(self, ms, level=1.0):
        # Blocking. Fine for bench tests; the main loop should not use this.
        self.set(level)
        time.sleep_ms(ms)
        self.off()
