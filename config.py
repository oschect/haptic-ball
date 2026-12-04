# config.py  - network and tuning settings. Same file on both balls.
# Pins and hardware constants live in hardware.py, so there is one place to change them.

# Broker. Public and unauthenticated: the topic prefix in creds.py is the
# only thing keeping strangers off your topics.
BROKER = "test.mosquitto.org"
PORT = 1883
KEEPALIVE_S = 60     # broker drops us after ~1.5x this with no traffic

# Squeeze detection, in mV (from squeeze_detect.py)
PRESS_MV = 400       # fire above this
RELEASE_MV = 200     # re-arm below this

# Buzz when the partner squeezes
BUZZ_MS = 250        # length of one buzz
BUZZ_LEVEL = 1.0     # 0 to 1, where 1 is the motor's rated voltage
BLANK_MS = 100       # ignore the FSR this long after a buzz ends (motor noise); measure it
SUPPLY_CHECK_MS = 10000   # how often to re-read the battery and rescale motor duty
