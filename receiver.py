"""Получение показаний по расписанию и хранение последних значений."""
import math
import time
from collections import deque

RATE_HZ = 1
WINDOW = 5


def ticks(count, live=True):
    # Планируем относительно начала сеанса, чтобы не накапливать задержку обработки.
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

    def receive(self, t):
        x = self.source(t)
        # Масса лотка обнулена. Небольшие отрицательные отклонения
        # у пустой кормушки и временная нагрузка от птицы допустимы.
        if type(x) not in (int, float) or not math.isfinite(x) or not -2 <= x <= 550:
            return None
        self.buffer.append(x)
        return x
