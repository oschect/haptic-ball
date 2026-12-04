# ball.py  - squeeze this ball and the partner buzzes, and vice versa.
# Rename to main.py on the board so it runs on every boot.
#
# Topics: each ball publishes only to its own, and subscribes to its partner's.
#   <prefix>/ball/<id>/squeeze   sequence number, not retained
#   <prefix>/ball/<id>/status    "online"/"offline", retained, offline is the Last Will
import time
from umqtt.simple import MQTTClient, MQTTException
import config
import creds
import hardware
import me
import wifi


def topic(who, what):
    # Bytes, because the callback receives bytes and b"x" != "x"
    return ("%s/ball/%s/%s" % (creds.PREFIX, who, what)).encode()


T_MY_SQZ = topic(me.ME, "squeeze")
T_MY_STATUS = topic(me.ME, "status")
T_PEER_SQZ = topic(me.PEER, "squeeze")
T_PEER_STATUS = topic(me.PEER, "status")

# Motor first: its PWM starts at 0 duty, so the motor can't run while we connect.
motor = hardware.Motor()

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
            print("online as", me.ME, ip, "RSSI", wifi.rssi(),
                  "battery %.2f V" % motor.supply_v)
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
    last_supply = time.ticks_ms()
    buzz_end = None                # when the current buzz should stop; None = not buzzing
    blank_until = time.ticks_ms()
    armed = True
    seq = 0

    while True:
        try:
            c.check_msg()                  # non-blocking, unlike wait_msg()
            now = time.ticks_ms()

            # Start a buzz. Non-blocking: the loop keeps checking MQTT while it runs.
            if pending_buzz:
                pending_buzz = False
                print("BUZZ")
                motor.set(config.BUZZ_LEVEL)
                buzz_end = time.ticks_add(now, config.BUZZ_MS)

            # Stop it when time is up, then ignore the FSR briefly (motor noise)
            if buzz_end is not None and time.ticks_diff(now, buzz_end) >= 0:
                motor.off()
                buzz_end = None
                blank_until = time.ticks_add(now, config.BLANK_MS)

            # Squeeze detection, only when the motor is quiet
            if buzz_end is None and time.ticks_diff(now, blank_until) >= 0:
                mv = hardware.fsr_mv()
                if armed and mv > config.PRESS_MV:
                    armed = False
                    seq += 1
                    c.publish(T_MY_SQZ, str(seq))   # not retained: old squeezes must not replay
                    print("sent", seq, "(%d mV)" % mv)
                elif not armed and mv < config.RELEASE_MV:
                    armed = True

            # Battery drifts as it drains; rescale motor duty while it's off
            if buzz_end is None and time.ticks_diff(now, last_supply) > config.SUPPLY_CHECK_MS:
                motor.update_supply()
                last_supply = now

            # umqtt.simple never pings on its own; ping at half the keepalive
            if time.ticks_diff(now, last_ping) > config.KEEPALIVE_S * 500:
                c.ping()
                last_ping = now

            time.sleep_ms(10)

        except OSError as e:
            # Dead socket shows up here: from publish/ping, or check_msg
            # raising OSError(-1) when the broker closes the connection.
            print("lost connection:", repr(e))
            motor.off()
            buzz_end = None
            try:
                c.disconnect()
            except Exception:
                pass
            c = connect_forever()
            last_ping = time.ticks_ms()


try:
    run()
finally:
    # Ctrl+C or a crash mid-buzz would otherwise leave the PWM running
    motor.off()
