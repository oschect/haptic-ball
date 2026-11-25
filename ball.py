# ball.py  - squeeze this ball and the partner buzzes, and vice versa.
# Rename to main.py on the board so it runs on every boot.
#
# Topics: each ball publishes only to its own, and subscribes to its partner's.
#   <prefix>/ball/<id>/squeeze   sequence number, not retained
#   <prefix>/ball/<id>/status    "online"/"offline", retained, offline is the Last Will
import time
from machine import ADC, Pin
from umqtt.simple import MQTTClient, MQTTException
import config
import creds
import me
import wifi


def topic(who, what):
    # Bytes, because the callback receives bytes and b"x" != "x"
    return ("%s/ball/%s/%s" % (creds.PREFIX, who, what)).encode()


T_MY_SQZ = topic(me.ME, "squeeze")
T_MY_STATUS = topic(me.ME, "status")
T_PEER_SQZ = topic(me.PEER, "squeeze")
T_PEER_STATUS = topic(me.PEER, "status")

# ---- Hardware ----
gate = Pin(config.GATE_PIN, Pin.OUT, value=0)   # low from the start: no twitch at boot
adc = ADC(Pin(config.FSR_PIN), atten=ADC.ATTN_11DB)


def read_mv(n=8):
    t = 0
    for _ in range(n):
        t += adc.read_uv()
    return t / n / 1000


def buzz():
    print("BUZZ")
    gate.value(1)
    time.sleep_ms(config.PULSE_MS)
    gate.value(0)


# ---- Incoming messages ----
pending_buzz = False
last_peer_seq = None


def on_msg(t, msg):
    # Runs inside check_msg(). Only record what happened; the main loop acts.
    global pending_buzz, last_peer_seq
    if t == T_PEER_SQZ:
        try:
            seq = int(msg)
        except ValueError:
            return   # public broker: ignore anything malformed
        if last_peer_seq is not None:
            if seq <= last_peer_seq:
                print("partner restarted")
            elif seq > last_peer_seq + 1:
                print("missed", seq - last_peer_seq - 1)
        last_peer_seq = seq
        pending_buzz = True
    elif t == T_PEER_STATUS:
        print("partner is", msg.decode())


# ---- Connection ----
def mqtt_connect():
    c = MQTTClient(creds.PREFIX + "-" + me.ME, config.BROKER,   # ID must be unique per ball
                   port=config.PORT, keepalive=config.KEEPALIVE_S)
    c.set_callback(on_msg)
    c.set_last_will(T_MY_STATUS, b"offline", retain=True)
    c.connect()                    # clean session: broker forgets subscriptions...
    c.subscribe(T_PEER_SQZ)        # ...so resubscribe on every connect
    c.subscribe(T_PEER_STATUS)
    c.publish(T_MY_STATUS, b"online", retain=True)
    return c


def connect_forever():
    delay = 1
    while True:
        try:
            ip = wifi.connect()
            c = mqtt_connect()
            print("online as", me.ME, ip, "RSSI", wifi.rssi())
            return c
        except (OSError, RuntimeError, MQTTException) as e:
            print("connect failed:", repr(e), "- retry in", delay, "s")
            time.sleep(delay)
            delay = min(delay * 2, 30)   # backoff: 1, 2, 4 ... 30 s


# ---- Main loop ----
def run():
    global pending_buzz
    c = connect_forever()
    last_ping = time.ticks_ms()
    blank_until = time.ticks_ms()
    armed = True
    seq = 0

    while True:
        try:
            c.check_msg()                  # non-blocking, unlike wait_msg()

            if pending_buzz:
                pending_buzz = False
                buzz()
                blank_until = time.ticks_add(time.ticks_ms(), config.BLANK_MS)

            now = time.ticks_ms()
            if time.ticks_diff(now, blank_until) >= 0:
                mv = read_mv()
                if armed and mv > config.PRESS_MV:
                    armed = False
                    seq += 1
                    c.publish(T_MY_SQZ, str(seq))   # not retained: old squeezes must not replay
                    print("sent", seq, "(%d mV)" % mv)
                elif not armed and mv < config.RELEASE_MV:
                    armed = True

            # umqtt.simple never pings on its own; ping at half the keepalive
            if time.ticks_diff(now, last_ping) > config.KEEPALIVE_S * 500:
                c.ping()
                last_ping = now

            time.sleep_ms(10)

        except OSError as e:
            # Dead socket shows up here: from publish/ping, or check_msg
            # raising OSError(-1) when the broker closes the connection.
            print("lost connection:", repr(e))
            try:
                c.disconnect()
            except Exception:
                pass
            c = connect_forever()
            last_ping = time.ticks_ms()


run()
