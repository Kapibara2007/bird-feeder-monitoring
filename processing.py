"""Обработка без округления перед сравнением с порогом."""
CAPACITY = 500
THRESHOLD = 20


def analyse(buffer):
    mean = sum(buffer) / len(buffer)
    percent = min(100, max(0, mean * 100 / CAPACITY))
    return mean, percent, percent < THRESHOLD
