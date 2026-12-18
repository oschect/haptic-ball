# mqtt_test.py  - one-command check that this board's network path works.
# Subscribes to a topic, publishes to it, and times each message coming back.
# A message only returns if Wi-Fi, TCP, the MQTT session, publish, subscribe
# and the callback all work, so a pass here clears everything below ball.py.
import time
from umqtt.simple import MQTTClient
import config
import creds
import me
import wifi

TOPIC = ("%s/test/%s" % (creds.PREFIX, me.ME)).encode()
got = []


def on_msg(topic, msg):
    got.append(time.ticks_ms())


print("Wi-Fi:", wifi.connect(), "RSSI", wifi.rssi())

c = MQTTClient(creds.PREFIX + "-" + me.ME + "-test", config.BROKER,
               port=config.PORT, keepalive=config.KEEPALIVE_S)
c.set_callback(on_msg)
t0 = time.ticks_ms()
c.connect(timeout=config.CONNECT_TIMEOUT_S)
print("Broker connected in %d ms" % time.ticks_diff(time.ticks_ms(), t0))
c.subscribe(TOPIC)

rtts = []
for i in range(5):
    got.clear()
    sent = time.ticks_ms()
    c.publish(TOPIC, str(i))
    while not got and time.ticks_diff(time.ticks_ms(), sent) < 3000:
        c.check_msg()
        time.sleep_ms(5)
    if got:
        rtts.append(time.ticks_diff(got[0], sent))
        print("msg %d: %d ms" % (i, rtts[-1]))
    else:
        print("msg %d: LOST" % i)
    time.sleep_ms(300)

c.disconnect()
if rtts:
    print("PASS %d/5, round trip %d-%d ms" % (len(rtts), min(rtts), max(rtts)))
else:
    print("FAIL: nothing came back")
