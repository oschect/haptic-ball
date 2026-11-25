# config.py  - settings that aren't secret. Same file on both balls.

# Broker. Public and unauthenticated: the topic prefix in creds.py is the
# only thing keeping strangers off your topics.
BROKER = "test.mosquitto.org"
PORT = 1883
KEEPALIVE_S = 60     # broker drops us after ~1.5x this with no traffic

# Pins (XIAO ESP32-C3)
FSR_PIN = 3          # D1, on ADC1 (ADC2 is unreliable with Wi-Fi on)
GATE_PIN = 10        # D10, motor MOSFET gate (matches hardware.py on hardware-wiring)

# Squeeze detection, in mV (from squeeze_detect.py)
PRESS_MV = 400       # fire above this
RELEASE_MV = 200     # re-arm below this

# Motor
PULSE_MS = 250       # length of one buzz
BLANK_MS = 100       # ignore the FSR this long after a buzz (motor noise)
