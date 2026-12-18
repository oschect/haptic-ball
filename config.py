# config.py  - network and tuning settings. Same file on both balls.
# Pins, hardware constants and squeeze thresholds live in hardware.py, so
# there is one place to change them.

# Broker. Public and unauthenticated: the topic prefix in creds.py is the
# only thing keeping strangers off your topics.
BROKER = "test.mosquitto.org"
PORT = 1883
KEEPALIVE_S = 60          # broker drops us after ~1.5x this with no traffic
CONNECT_TIMEOUT_S = 5     # give up on the broker after this, instead of hanging
RETRY_MS = 5000           # wait between reconnect attempts

# Buzz when the partner squeezes
BUZZ_MS = 250             # length of one buzz
BUZZ_LEVEL = 1.0          # used when a message carries no strength (0 to 1)
COOLDOWN_MS = 600         # ignore partner squeezes this soon after a buzz starts
BLANK_MS = 100            # ignore the FSR this long after a buzz ends (motor noise); measure it
SUPPLY_CHECK_MS = 10000   # how often to re-read the battery and rescale motor duty
