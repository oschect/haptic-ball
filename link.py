# MQTT link between the two plushies.
#
# Each plush publishes its squeezes to <prefix>/<its id>/squeeze and listens
# on <prefix>/<peer id>/squeeze, so it never hears its own messages. The
# message is the squeeze strength as text, "0.00" to "1.00". "press" and
# "hard" are accepted too, so you can type them by hand in MQTT Explorer.
#
# umqtt.simple has no reconnect of its own. service() is called from the
# main loop: while the link is up it checks for messages and pings the
# broker, and while it is down it retries on a timer. Every step either
# returns quickly or has a short timeout, so the squeeze loop keeps running.
#
# Settings read from creds.py: TOPIC_PREFIX (required), MQTT_BROKER and
# MQTT_PORT (optional, default to a public broker on the plain port).

import time
import wifi
import creds
from umqtt.simple import MQTTClient

BROKER = getattr(creds, "MQTT_BROKER", "broker.hivemq.com")
PORT = getattr(creds, "MQTT_PORT", 1883)
KEEPALIVE_S = 30     # broker drops us after this long with no traffic
PING_MS = 15_000     # so ping at half that
RETRY_MS = 5_000     # wait between reconnect attempts
CONNECT_TIMEOUT_S = 3

WORDS = {b"press": 0.5, b"hard": 1.0}


class Link:
    def __init__(self, device_id, peer_id, on_level):
        prefix = creds.TOPIC_PREFIX
        self.pub_topic = "{}/{}/squeeze".format(prefix, device_id).encode()
        self.sub_topic = "{}/{}/squeeze".format(prefix, peer_id).encode()
        self.status_topic = "{}/{}/status".format(prefix, device_id).encode()
        # Client IDs must be unique on the broker, or two clients keep
        # kicking each other off. The prefix makes it unique to this project.
        self.client_id = "{}-{}".format(prefix, device_id)
        self.on_level = on_level
        self.client = None
        self.up = False
        self.next_try = time.ticks_ms()
        self.last_ping = time.ticks_ms()

    # ---- called from the main loop ----

    def service(self):
        now = time.ticks_ms()
        if not self.up:
            if time.ticks_diff(now, self.next_try) >= 0:
                self.next_try = time.ticks_add(now, RETRY_MS)
                self._connect()
            return
        if not wifi.wlan.isconnected():
            self._drop("Wi-Fi lost")
            return
        try:
            self.client.check_msg()          # runs _on_msg if anything arrived
            if time.ticks_diff(now, self.last_ping) > PING_MS:
                self.client.ping()
                self.last_ping = now
        except OSError as e:
            self._drop(e)

    def send(self, level):
        """Publish one squeeze. Returns False if the link is down."""
        if not self.up:
            return False
        try:
            self.client.publish(self.pub_topic, "{:.2f}".format(level))
            return True
        except OSError as e:
            self._drop(e)
            return False

    # ---- internals ----

    def _connect(self):
        try:
            # timeout_ms=0: start (or keep waiting on) the Wi-Fi join without
            # blocking. "timed out" here only means "not joined yet".
            wifi.connect(timeout_ms=0)
        except RuntimeError as e:
            if "timed out" not in str(e):
                print("Wi-Fi:", e)
            return
        except OSError as e:                 # radio busy or in a bad state; try again later
            print("Wi-Fi error:", e)
            return
        try:
            c = MQTTClient(self.client_id, BROKER, port=PORT, keepalive=KEEPALIVE_S)
            c.set_callback(self._on_msg)
            # If we vanish without saying goodbye, the broker posts "offline"
            # for us. Retained, so anyone who subscribes later still sees it.
            c.set_last_will(self.status_topic, b"offline", retain=True)
            c.connect(timeout=CONNECT_TIMEOUT_S)
            c.subscribe(self.sub_topic)
            c.publish(self.status_topic, b"online", retain=True)
        except OSError as e:
            print("MQTT connect failed:", e)
            return
        self.client = c
        self.up = True
        self.last_ping = time.ticks_ms()
        print("link up:", BROKER, "listening on", self.sub_topic.decode())

    def _drop(self, why):
        print("link down:", why)
        try:
            self.client.sock.close()
        except Exception:
            pass
        self.client = None
        self.up = False
        self.next_try = time.ticks_ms()      # first retry straight away

    def _on_msg(self, topic, msg):
        if topic != self.sub_topic:
            return
        msg = msg.strip().lower()
        if msg in WORDS:
            level = WORDS[msg]
        else:
            try:
                level = float(msg)
            except ValueError:
                print("ignored message:", msg)
                return
        self.on_level(max(0.0, min(1.0, level)))
