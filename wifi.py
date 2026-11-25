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
        return wlan.ifconfig()[0]

    if wlan.status() != network.STAT_CONNECTING:
        wlan.disconnect()
        wlan.connect(creds.SSID, creds.PASSWORD)

    start = time.ticks_ms()
    while not wlan.isconnected():
        if wlan.status() in FAILED:
            raise RuntimeError("Wi-Fi failed: " + status_name())
        if time.ticks_diff(time.ticks_ms(), start) > timeout_ms:
            raise RuntimeError("Wi-Fi timed out: " + status_name())
        time.sleep_ms(100)
    return wlan.ifconfig()[0]

def rssi():
    return wlan.status("rssi")
