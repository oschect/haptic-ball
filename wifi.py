import network
import time
import creds

wlan = network.WLAN(network.STA_IF)

STATUS_NAMES = {getattr(network, n): n for n in dir(network) if n.startswith("STAT_")}

def status_name():
    s = wlan.status()
    return STATUS_NAMES.get(s, str(s))

FAILED = set()
for n in ("STAT_NO_AP_FOUND", "STAT_WRONG_PASSWORD", "STAT_BEACON_TIMEOUT",
          "STAT_ASSOC_FAIL", "STAT_HANDSHAKE_TIMEOUT"):
    if hasattr(network, n):
        FAILED.add(getattr(network, n))

def connect(timeout_ms=10000):
    wlan.active(True)
    if wlan.isconnected():
        return wlan.ipconfig("addr4")[0]

    if wlan.status() != network.STAT_CONNECTING:
        wlan.disconnect()
        # Keep the radio awake. With power saving on (the default), incoming
        # MQTT messages wait for the radio's next wake-up, which delays the
        # buzz. Set here, while the radio is idle: changing it mid-join
        # fails with "Wifi Internal State Error".
        wlan.config(pm=wlan.PM_NONE)
        wlan.connect(creds.SSID, creds.PASSWORD)

    start = time.ticks_ms()
    while not wlan.isconnected():
        if wlan.status() in FAILED:
            raise RuntimeError("Wi-Fi failed: " + status_name())
        if time.ticks_diff(time.ticks_ms(), start) > timeout_ms:
            raise RuntimeError("Wi-Fi timed out: " + status_name())
        time.sleep_ms(100)
    return wlan.ipconfig("addr4")[0]

def rssi():
    return wlan.status("rssi")
