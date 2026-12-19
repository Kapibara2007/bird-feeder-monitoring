from adc import encode, decode
from integrity import checksum
import time
from collections import deque

RATE_HZ = 1
WINDOW = 5


def ticks(count, live=True):
    start = time.monotonic()
    for i in range(count):
        t = i / RATE_HZ
        if live:
            time.sleep(max(0, start + t - time.monotonic()))
        yield t


class Receiver:
    def __init__(self, source):
        self.source = source
        self.buffer = deque(maxlen=WINDOW)

    def accept(self, t, code, crc):
        try:
            weight = decode(code)
        except ValueError:
            return None
        if checksum(t, code) != crc:
            return None
        self.buffer.append(weight)
        return weight

    def receive(self, t):
        raw = self.source(t)
        try:
            code = encode(raw)
        except ValueError:
            return None
        crc = checksum(t, code)
        weight = self.accept(t, code, crc)
        if weight is None:
            return None
        return raw, code, weight, crc
