# partner.py  - runs on your COMPUTER, not the board. Plays the other ball.
#
# Prints every squeeze and status change from the board, and sends the board
# a squeeze each time you press Enter (type a level first for a softer one),
# so you can test one ball on its own. It uses the same topics and message
# format as a real ball, so the board can't tell the difference.
#
# Setup (once): pip install -r requirements-dev.txt
# Run from the repo folder, so it picks up creds.py, config.py and me.py:
#   python partner.py
import time
import paho.mqtt.client as mqtt
import config
import creds
import me

BOARD = me.ME     # the board on your desk
AS = me.PEER      # who this script pretends to be


def topic(who, what):
    return "%s/ball/%s/%s" % (creds.PREFIX, who, what)


T_MY_SQZ = topic(AS, "squeeze")
T_MY_STATUS = topic(AS, "status")
T_BOARD_ALL = topic(BOARD, "+")   # + matches one level: squeeze and status

started = time.monotonic()


def stamp():
    return "%7.2f s" % (time.monotonic() - started)


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        print("broker refused:", reason_code)
        return
    # Subscribe here, not once at startup: paho reconnects by itself after
    # a drop, and like the board it needs to resubscribe every time.
    client.subscribe(T_BOARD_ALL)
    client.publish(T_MY_STATUS, "online", retain=True)
    print(stamp(), "connected as ball", AS, "- watching ball", BOARD)


def on_message(client, userdata, msg):
    what = msg.topic.rsplit("/", 1)[-1]
    text = msg.payload.decode(errors="replace")
    if what == "squeeze":
        seq, _, level = text.partition(":")
        print(stamp(), "board squeezed  #" + seq, "level " + level if level else "")
    elif what == "status":
        print(stamp(), "board is", text, "(retained)" if msg.retain else "")


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                     client_id=creds.PREFIX + "-" + AS + "-computer")
client.will_set(T_MY_STATUS, "offline", retain=True)
client.on_connect = on_connect
client.on_message = on_message
client.connect(config.BROKER, config.PORT, keepalive=config.KEEPALIVE_S)
client.loop_start()   # network runs in a background thread; input() below stays free

print("Enter = full-strength squeeze, a number then Enter (0.4) = that strength, q + Enter = quit")
seq = 0
try:
    while True:
        line = input().strip().lower()
        if line == "q":
            break
        try:
            level = min(1.0, max(0.0, float(line))) if line else 1.0
        except ValueError:
            print("type a number from 0 to 1, or just press Enter")
            continue
        seq += 1
        client.publish(T_MY_SQZ, "%d:%.2f" % (seq, level))
        print(stamp(), "sent squeeze    #%d level %.2f" % (seq, level))
except (KeyboardInterrupt, EOFError):
    pass

# A clean exit: say offline ourselves, since the broker only sends the
# Last Will when a client vanishes without disconnecting.
client.publish(T_MY_STATUS, "offline", retain=True).wait_for_publish(2)
client.disconnect()
client.loop_stop()
print("bye")
