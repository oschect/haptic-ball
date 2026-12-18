# ball.py  - squeeze this ball and the partner buzzes, and vice versa.
# Rename to main.py on the board so it runs on every boot.
#
# Topics: each ball publishes only to its own, and subscribes to its partner's.
#   <prefix>/ball/<id>/squeeze   "<seq>:<level>", not retained
#   <prefix>/ball/<id>/status    "online"/"offline", retained, offline is the Last Will
#
# The loop never waits on the network for long. While the link is down it
# keeps reading the FSR and tries to reconnect every RETRY_MS; each try
# returns within CONNECT_TIMEOUT_S at worst.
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
pending_level = None      # strength of a partner squeeze waiting to be buzzed
last_peer_seq = None


def parse_squeeze(msg):
    # b"12:0.65" -> (12, 0.65). b"12" -> (12, BUZZ_LEVEL). Raises ValueError if malformed.
    seq, _, level = msg.partition(b":")
    seq = int(seq)
    level = float(level) if level else config.BUZZ_LEVEL
    return seq, max(0.0, min(1.0, level))


def on_msg(t, msg):
    # Runs inside check_msg(). Only record what happened; the main loop acts.
    global pending_level, last_peer_seq
    if t == T_PEER_SQZ:
        try:
            seq, level = parse_squeeze(msg)
        except ValueError:
            return   # public broker: ignore anything malformed
        if last_peer_seq is not None:
            if seq <= last_peer_seq:
                print("partner restarted")
            elif seq > last_peer_seq + 1:
                print("missed", seq - last_peer_seq - 1)
        last_peer_seq = seq
        pending_level = level
    elif t == T_PEER_STATUS:
        print("partner is", msg.decode())


# ---- Connection ----
def mqtt_connect():
    c = MQTTClient(creds.PREFIX + "-" + me.ME, config.BROKER,   # ID must be unique per ball
                   port=config.PORT, keepalive=config.KEEPALIVE_S)
    c.set_callback(on_msg)
    c.set_last_will(T_MY_STATUS, b"offline", retain=True)
    # Without a timeout, a firewall that silently drops the connection
    # would leave the board waiting here forever.
    c.connect(timeout=config.CONNECT_TIMEOUT_S)   # clean session: broker forgets subscriptions...
    c.subscribe(T_PEER_SQZ)        # ...so resubscribe on every connect
    c.subscribe(T_PEER_STATUS)
    c.publish(T_MY_STATUS, b"online", retain=True)
    return c


def try_connect():
    """One quick attempt. Returns a client, or None if not connected yet."""
    try:
        # timeout_ms=0: start the Wi-Fi join, or check on one already
        # running, without waiting. "timed out" only means not joined yet.
        ip = wifi.connect(timeout_ms=0)
    except RuntimeError as e:
        if "timed out" not in str(e):
            print("Wi-Fi:", e)
        return None
    except OSError as e:
        print("Wi-Fi error:", repr(e))
        return None
    try:
        c = mqtt_connect()
    except (OSError, MQTTException) as e:
        print("broker connect failed:", repr(e))
        return None
    print("online as", me.ME, ip, "RSSI", wifi.rssi(),
          "supply %.2f V" % motor.supply_v)
    return c


def drop(c, why):
    print("lost connection:", why)
    try:
        c.sock.close()             # just close: the broker then sends our "offline"
    except Exception:
        pass


# ---- Main loop ----
def run():
    global pending_level
    c = None
    next_try = time.ticks_ms()
    last_ping = time.ticks_ms()
    last_supply = time.ticks_ms()
    buzz_end = None                # when the current buzz should stop; None = not buzzing
    last_buzz = time.ticks_add(time.ticks_ms(), -config.COOLDOWN_MS)
    blank_until = time.ticks_ms()
    armed = True
    seq = 0

    while True:
        now = time.ticks_ms()

        # Network: reconnect on a timer while down, never mid-buzz (a slow
        # attempt would leave the motor running)
        if c is None:
            if buzz_end is None and time.ticks_diff(now, next_try) >= 0:
                next_try = time.ticks_add(now, config.RETRY_MS)
                c = try_connect()
                last_ping = time.ticks_ms()
        else:
            try:
                if not wifi.wlan.isconnected():
                    raise OSError("Wi-Fi dropped")
                c.check_msg()                  # non-blocking, unlike wait_msg()
                # umqtt.simple never pings on its own; ping at half the keepalive
                if time.ticks_diff(now, last_ping) > config.KEEPALIVE_S * 500:
                    c.ping()
                    last_ping = now
            except OSError as e:
                # Dead socket shows up here: from ping, or check_msg raising
                # OSError(-1) when the broker closes the connection.
                drop(c, repr(e))
                c = None
                next_try = now

        now = time.ticks_ms()

        # Start a buzz. Non-blocking: the loop keeps checking MQTT while it runs.
        if pending_level is not None:
            if time.ticks_diff(now, last_buzz) >= config.COOLDOWN_MS:
                print("BUZZ %.2f" % pending_level)
                motor.set(pending_level)
                buzz_end = time.ticks_add(now, config.BUZZ_MS)
                last_buzz = now
            pending_level = None

        # Stop it when time is up, then ignore the FSR briefly (motor noise)
        if buzz_end is not None and time.ticks_diff(now, buzz_end) >= 0:
            motor.off()
            buzz_end = None
            blank_until = time.ticks_add(now, config.BLANK_MS)

        # Squeeze detection, only when the motor is quiet
        if buzz_end is None and time.ticks_diff(now, blank_until) >= 0:
            mv = hardware.fsr_mv()
            if armed and mv > hardware.PRESS_MV:
                armed = False
                time.sleep_ms(30)              # let the squeeze build before measuring it
                mv = max(mv, hardware.fsr_mv())
                level = hardware.strength(mv)
                seq += 1
                if c is None:
                    print("squeeze", seq, "(%d mV) not sent: offline" % mv)
                else:
                    try:
                        # not retained: old squeezes must not replay
                        c.publish(T_MY_SQZ, "%d:%.2f" % (seq, level))
                        print("sent", seq, "(%d mV, level %.2f)" % (mv, level))
                    except OSError as e:
                        drop(c, repr(e))
                        c = None
                        next_try = now
            elif not armed and mv < hardware.RELEASE_MV:
                armed = True

        # Battery drifts as it drains; rescale motor duty while it's off
        if buzz_end is None and time.ticks_diff(now, last_supply) > config.SUPPLY_CHECK_MS:
            motor.update_supply()
            last_supply = now

        time.sleep_ms(10)


try:
    run()
finally:
    # Ctrl+C or a crash mid-buzz would otherwise leave the PWM running
    motor.off()
