from machine import ADC, Pin
import time

adc = ADC(Pin(3), atten=ADC.ATTN_11DB)

def read_mv(n=16):
    total = 0
    for _ in range(n):
        total += adc.read_uv()
    return total / n / 1000

while True:
    print(read_mv())
    time.sleep_ms(10)