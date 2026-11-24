from machine import ADC, Pin
import time

adc = ADC(Pin(3), atten=ADC.ATTN_11DB)

PRESS_MV = 400     # fire above this
RELEASE_MV = 200   # re-arm below this

def read_mv(n=8):
    t = 0
    for _ in range(n):
        t += adc.read_uv()
    return t / n / 1000

armed = True
while True:
    mv = read_mv()
    if armed and mv > PRESS_MV:
        print("SQUEEZE", mv)
        armed = False
    elif not armed and mv < RELEASE_MV:
        armed = True
    time.sleep_ms(10)